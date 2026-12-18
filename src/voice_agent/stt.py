"""Prepare speech audio and transcribe it with the configured STT model."""

from math import gcd
import os
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

if TYPE_CHECKING:
    from voice_agent.models import SttModel

SAMPLE_RATE = 16_000


def read_wav(path: Path) -> np.ndarray:
    """Decode a WAV into a 1-D float32 array at 16 kHz."""
    with sf.SoundFile(path) as wav:
        if wav.format not in {"WAV", "WAVEX", "RF64"}:
            raise ValueError(f"Expected a WAV file: {path}")
        audio = wav.read(dtype="float32", always_2d=True)
        sample_rate = wav.samplerate
    if not audio.size:
        raise ValueError(f"WAV file has no audio: {path}")

    pcm = audio.mean(axis=1)
    if sample_rate != SAMPLE_RATE:
        factor = gcd(SAMPLE_RATE, sample_rate)
        pcm = resample_poly(pcm, SAMPLE_RATE // factor, sample_rate // factor)
    return np.ascontiguousarray(pcm, dtype=np.float32)


BACKENDS = ("cpu", "auto", "cpu_accel", "vulkan", "metal", "cuda", "rocm")


def stt_backend(value: str | None = None) -> str:
    """Compute backend: a flag, else SAYLO_STT_BACKEND, else "cpu".

    CPU works on every machine, so it is the default. "auto" lets
    transcribe-cpp pick a GPU when one is usable; naming one (vulkan, metal,
    cuda, rocm) fails loudly if it is missing.
    """
    backend = value or os.environ.get("SAYLO_STT_BACKEND") or "cpu"
    if backend not in BACKENDS:
        raise ValueError(f"Unknown STT backend {backend!r}. Use one of: {', '.join(BACKENDS)}")
    return backend


def transcribe_pcm(pcm: np.ndarray, model: "SttModel | Path", backend: str = "cpu") -> str:
    """Transcribe normalized in-memory audio with the model's engine."""
    from voice_agent.models import SttModel

    if not isinstance(model, SttModel):
        model = SttModel(Path(model))
    if model.runtime != "transcribe-cpp":
        raise ValueError(f"Saylo has no engine for runtime {model.runtime!r} yet.")

    from transcribe_cpp import BackendError, Model

    try:
        loaded = Model(model.path, backend=backend)
    except BackendError as error:
        raise RuntimeError(
            f"The {backend!r} compute backend is not available on this computer. "
            "Use --backend cpu (works everywhere) or --backend auto."
        ) from error
    with loaded, loaded.session() as session:
        return session.run(pcm).text
