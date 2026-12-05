"""Run the bundled Star Trek voice as a local Windows HTTP server."""

import argparse
from contextlib import closing
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
from itertools import chain
import json
import logging
import os
from pathlib import Path
import socket
import subprocess
import sys
from threading import Lock
import urllib.error
import urllib.request
import wave

from voice_models import MODEL_NAME, load_engine
from voice_reference import ROOT


ADDRESS = "127.0.0.1"
PORT = 8876
ENVIRONMENT_PYTHON = ROOT / ".tts-environments" / "faster" / "Scripts" / "python.exe"
MAX_TEXT = 500
MAX_BODY = 8192
LOG = logging.getLogger("voice-server")


class SpeechServer(ThreadingHTTPServer):
    allow_reuse_address = False

    def __init__(self, port, synthesize):
        self.model = MODEL_NAME
        self.synthesize = synthesize
        self.generation = Lock()
        super().__init__((ADDRESS, port), SpeechRequest)

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(30)
        return connection, address


class SpeechRequest(BaseHTTPRequestHandler):
    def send_json(self, status, value):
        self.send_bytes(status, "application/json", json.dumps(value).encode("utf-8"))

    def send_bytes(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"status": "ready", "model": self.server.model, "voice": "star-trek-computer"})
        else:
            self.send_json(404, {"error": "Unknown route"})

    def do_POST(self):
        if self.path != "/speech":
            self.send_json(404, {"error": "Unknown route"})
            return
        if self.headers.get("Origin") or self.headers.get("Host") not in {
            f"{ADDRESS}:{self.server.server_port}", f"localhost:{self.server.server_port}",
        }:
            self.send_json(403, {"error": "Use the local HTTP endpoint directly"})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Expected application/json"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                raise ValueError
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict) or not payload.keys() <= {"text", "format"}:
                raise ValueError
            text = payload.get("text")
            output = payload.get("format", "wav")
            if not isinstance(text, str) or not 0 < len(text.strip()) <= MAX_TEXT or output not in ("wav", "pcm"):
                raise ValueError
        except (ValueError, TimeoutError):
            self.send_json(400, {"error": f"Provide 1 to {MAX_TEXT} characters of text and format wav or pcm"})
            return

        with self.server.generation:
            self.speak(text.strip(), output)

    def speak(self, text, output):
        committed = False
        try:
            with closing(self.server.synthesize(text)) as audio:
                first = next(frame for frame in audio if frame[3])
                rate, width, channels, _ = first
                frames = (frame[3] for frame in chain((first,), audio))
                if output == "wav":
                    with io.BytesIO() as buffer:
                        with wave.open(buffer, "wb") as stream:
                            stream.setparams((channels, width, rate, 0, "NONE", "not compressed"))
                            stream.writeframes(b"".join(frames))
                        committed = True
                        self.send_bytes(200, "audio/wav", buffer.getvalue())
                    return

                committed = True
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("X-Audio-Format", "s16le")
                self.send_header("X-Audio-Sample-Rate", str(rate))
                self.send_header("X-Audio-Channels", str(channels))
                self.end_headers()
                for frame in frames:
                    self.wfile.write(frame)
        except (ConnectionError, TimeoutError):
            return
        except Exception:
            LOG.exception("Speech synthesis failed")
            if not committed:
                self.send_json(503, {"error": "Speech synthesis failed"})


def check_port_free(port):
    """Stop the start when the voice port is already occupied."""
    url = f"http://{ADDRESS}:{port}/health"
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            response.read()
    except urllib.error.HTTPError:
        raise RuntimeError(
            f"Port {port} is already in use. Start only one voice server at a time."
        ) from None
    except (http.client.RemoteDisconnected, socket.timeout):
        raise RuntimeError(
            f"Port {port} is held by a process that does not answer. "
            f"Find it with 'netstat -ano | findstr :{port}' and stop it with 'taskkill /PID <pid>'."
        ) from None
    except urllib.error.URLError as error:
        if isinstance(error.reason, (ConnectionRefusedError, socket.timeout)):
            return
        raise RuntimeError(
            f"Port {port} is already in use ({error.reason}). "
            f"Start only one voice server at a time."
        ) from None
    raise RuntimeError(
        f"Port {port} is already in use. Start only one voice server at a time."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--check-model", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    executable = ENVIRONMENT_PYTHON
    if not executable.is_file():
        parser.error("Faster Qwen environment missing. Run setup_tts.py first.")
    if Path(sys.executable).resolve() != executable.resolve():
        return subprocess.call([executable, __file__, *sys.argv[1:]], cwd=ROOT)

    for var in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[var] = "1"
    logging.basicConfig(level=logging.INFO)
    print(f"Loading {MODEL_NAME} and the bundled voice...", flush=True)
    synthesize = load_engine(local_only=True)
    if sum(len(frame[3]) for frame in synthesize("Computer online.")) == 0:
        raise RuntimeError("Model warmup returned no audio")
    if args.check_model:
        return 0
    try:
        check_port_free(args.port)
    except RuntimeError as error:
        parser.error(str(error))
    try:
        server = SpeechServer(args.port, synthesize)
    except OSError as error:
        parser.error(
            f"Port {args.port} could not be bound ({error}). "
            "Wait a few minutes or stop the other instance first."
        )
    with server:
        print(f"Ready at http://{ADDRESS}:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
