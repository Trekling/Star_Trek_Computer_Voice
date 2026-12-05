"""Create Faster Qwen WAV samples and record warm synthesis timings."""

import argparse
import io
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from urllib.request import Request, urlopen
import wave

from voice_models import MODEL_NAME, load_engine
from voice_reference import ROOT

SAMPLES = ROOT / "samples"
SEED = 3107
TEXTS = {
    "short": ("Diagnostics complete. All forty-two tests passed.",),
    "long": (
        "Analysis complete. The update is installed, and all forty-two tests passed.",
        "The local service is listening on port eight thousand eight hundred and seventy-six.",
        "If the service is unavailable, the terminal will continue to display complete responses.",
        "One item remains open. Restart the terminal to activate the new configuration.",
    ),
}


def encode_wav(rate, pcm, width=2, channels=1):
    with io.BytesIO() as buffer:
        with wave.open(buffer, "wb") as stream:
            stream.setparams((channels, width, rate, 0, "NONE", "not compressed"))
            stream.writeframes(pcm)
        return buffer.getvalue()


def measure(synthesize, segments):
    pcm = bytearray()
    first = None
    audio_format = None
    t0 = perf_counter()
    for segment in segments:
        for rate, width, channels, chunk in synthesize(segment):
            if not chunk:
                continue
            if first is None:
                first = perf_counter() - t0
                audio_format = (rate, width, channels)
            if audio_format != (rate, width, channels):
                raise RuntimeError("Audio format changed during synthesis")
            pcm.extend(chunk)
    elapsed = perf_counter() - t0
    if first is None:
        raise RuntimeError("The model returned no audio")
    rate, width, channels = audio_format
    duration = len(pcm) / (rate * width * channels)
    return encode_wav(rate, pcm, width, channels), first, elapsed, duration


def server_engine(base):
    def request(text, output):
        body = json.dumps({"text": text, "format": output}).encode()
        return urlopen(Request(base + "/speech", body, headers={"Content-Type": "application/json"}), timeout=180)

    def synthesize(text):
        with request(text, "pcm") as response:
            if response.headers["X-Audio-Format"] != "s16le":
                raise RuntimeError("Unexpected PCM format from speech server")
            rate = int(response.headers["X-Audio-Sample-Rate"])
            channels = int(response.headers["X-Audio-Channels"])
            # read1 returns available data without waiting to fill an entire block.
            while chunk := response.read1(65536):
                yield rate, 2, channels, chunk

    def wav_latency(segments):
        start = perf_counter()
        for segment in segments:
            with request(segment, "wav") as response:
                data = response.read()
            completed = perf_counter()
            with wave.open(io.BytesIO(data), "rb") as audio:
                if audio.getnframes() == 0:
                    raise RuntimeError("Speech server returned an empty WAV")
        return completed - start

    return synthesize, wav_latency


def run_samples(name, synthesize, repetitions, by_section=False, *, output_dir=SAMPLES, wav_latency=None):
    print(f"{name}: warming up", flush=True)
    measure(synthesize, ("Computer online.",))
    if wav_latency is not None:
        wav_latency(("Computer online.",))
    output_dir.mkdir(parents=True, exist_ok=True)
    for length, segments in TEXTS.items():
        # By default every run receives exactly the same complete text.
        inputs = segments if by_section else (" ".join(segments),)
        measurements = []
        for run in range(repetitions):
            audio, first, elapsed, duration = measure(synthesize, inputs)
            if run == 0:
                (output_dir / f"{name}-{length}.wav").write_bytes(audio)
            row = {"first_s": first, "total_s": elapsed, "audio_s": duration}
            if wav_latency is not None:
                row["wav_s"] = wav_latency(inputs)
            measurements.append(row)
            wav_timing = f", {row['wav_s']:.2f}s WAV" if wav_latency is not None else ""
            print(f"{name}/{length} #{run + 1}: {first:.2f}s first, {elapsed:.2f}s total, "
                  f"{duration:.2f}s audio{wav_timing}", flush=True)
        summary = {key: round(median(row[key] for row in measurements), 3)
                   for key in measurements[0]}
        report = {"text": " ".join(segments), "median": summary, "runs": measurements}
        (output_dir / f"{name}-{length}.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-base", help="Measure PCM and WAV requests against a running local server")
    parser.add_argument("--output-dir", type=Path, help="Override the directory for WAV and JSON reports")
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--sections", action="store_true", help="Synthesize one sentence at a time")
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("--repetitions must be positive")
    if args.server_base:
        base = args.server_base.rstrip("/")
        with urlopen(base + "/health", timeout=5) as response:
            health = json.load(response)
        if health.get("status") != "ready" or health.get("model") != MODEL_NAME:
            parser.error(f"Expected a ready {MODEL_NAME} server, got {health}")
        synthesize, wav_latency = server_engine(base)
    else:
        synthesize = load_engine(seed=SEED)
        wav_latency = None
    output_dir = args.output_dir or SAMPLES / "server-comparison"
    name = MODEL_NAME + ("-http" if args.server_base else "") + ("-sections" if args.sections else "")
    run_samples(name, synthesize, args.repetitions, args.sections, output_dir=output_dir, wav_latency=wav_latency)


if __name__ == "__main__":
    main()
