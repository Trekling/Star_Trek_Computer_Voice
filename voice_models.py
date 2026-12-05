"""Faster Qwen synthesis using the bundled Star Trek voice."""

from contextlib import closing

from voice_reference import REFERENCE, ROOT


MODEL_NAME = "faster-qwen-1.7b-xvector"
MODEL_REPOSITORY = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
MODEL_REVISION = "fd4b254389122332181a7c3db7f27e918eec64e3"
MODEL_FILES = (
    "config.json", "generation_config.json", "merges.txt", "model.safetensors",
    "preprocessor_config.json", "speech_tokenizer/*", "tokenizer_config.json", "vocab.json",
)


def download_model(*, local_only=False):
    from huggingface_hub import snapshot_download

    return snapshot_download(MODEL_REPOSITORY, revision=MODEL_REVISION, allow_patterns=list(MODEL_FILES),
                             local_files_only=local_only, local_dir=ROOT / ".model-cache" / MODEL_NAME)


def pcm_frames(audio, rate):
    import numpy as np

    samples = np.asarray(audio, dtype=np.float32).reshape(-1)
    pcm = (samples.clip(-1.0, 1.0) * 32767).astype("<i2").tobytes()
    return rate, 2, 1, pcm


def load_engine(*, local_only=False, seed=None):
    import torch

    torch.set_num_threads(4)
    if not torch.cuda.is_available():
        raise RuntimeError("Faster Qwen requires CUDA. Check the NVIDIA driver and CUDA-enabled PyTorch installation.")
    from faster_qwen3_tts import FasterQwen3TTS

    try:
        model = FasterQwen3TTS.from_pretrained(str(download_model(local_only=local_only)), device="cuda")
        prompt = model.model.create_voice_clone_prompt(
            ref_audio=str(REFERENCE), ref_text="", x_vector_only_mode=True,
        )
    except torch.cuda.OutOfMemoryError as exc:
        raise RuntimeError(
            f"{MODEL_NAME} needs more free GPU memory. Close other GPU workloads."
        ) from exc

    def synthesize(text):
        if seed is not None:
            torch.manual_seed(seed)
        try:
            with closing(model.generate_voice_clone_streaming(
                text=text, language="English", voice_clone_prompt=prompt, chunk_size=8,
            )) as chunks:
                for audio, rate, _ in chunks:
                    yield pcm_frames(audio, rate)
        except torch.cuda.OutOfMemoryError as exc:
            raise RuntimeError(
                f"{MODEL_NAME} ran out of GPU memory. Close other GPU workloads."
            ) from exc

    return synthesize
