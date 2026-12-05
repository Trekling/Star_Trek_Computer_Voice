"""Install Faster Qwen 1.7B X-Vector and prepare the offline Windows server."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ENVIRONMENTS = ROOT / ".tts-environments"
ENVIRONMENT = ENVIRONMENTS / "faster"
FASTER_QWEN = "faster-qwen3-tts==0.5.4"
QWEN_TTS_HF = "qwen-tts-hf==0.1.1.post1"
TRANSFORMERS = "transformers==5.15.1"
PYTORCH_INDEX = "https://download.pytorch.org/whl/cu128"


def run(*command, env=None):
    subprocess.run(command, cwd=ROOT, env=env, check=True)


def install_uv():
    executable = ENVIRONMENTS / "bootstrap" / "Scripts" / "python.exe"
    if not executable.is_file():
        run(sys.executable, "-m", "venv", str(executable.parent.parent))
    if subprocess.run([executable, "-m", "uv", "--version"], capture_output=True).returncode:
        run(executable, "-m", "pip", "install", "--disable-pip-version-check", "uv")
    return executable, "-m", "uv"


def install_environment(uv):
    executable = ENVIRONMENT / "Scripts" / "python.exe"
    if not executable.is_file():
        run(*uv, "venv", "--python", "3.11", str(ENVIRONMENT))
    pip = (*uv, "pip", "install", "--python", str(executable))
    run(*pip, "torch==2.9.1+cu128", "torchaudio==2.9.1+cu128", "--index", PYTORCH_INDEX)
    run(*pip, FASTER_QWEN, QWEN_TTS_HF, TRANSFORMERS)
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    if sys.platform != "win32":
        parser.error("This installer currently supports Windows.")
    executable = install_environment(install_uv())
    env = os.environ.copy()
    env.update(HF_HOME=str(ROOT / ".model-cache"), HF_HUB_DISABLE_XET="1")
    run(executable, "-c", "from voice_models import download_model; download_model()", env=env)
    run(executable, str(ROOT / "start_server.py"), "--check-model", env=env)
    print("Installed faster-qwen-1.7b-xvector. Start the server with: .\\start-server.ps1")


if __name__ == "__main__":
    main()
