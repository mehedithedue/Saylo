"""Prepare speech audio and transcribe it with Parakeet."""

from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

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


def transcribe_pcm(pcm: np.ndarray, model_path: Path) -> str:
    """Transcribe normalized in-memory audio on CPU."""
    from transcribe_cpp import Model

    with Model(model_path, backend="cpu") as model, model.session() as session:
        return session.run(pcm).text
