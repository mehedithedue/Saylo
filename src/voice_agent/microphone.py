"""Capture one utterance through FFmpeg's Linux PulseAudio input."""

import subprocess

import numpy as np

from voice_agent.stt import SAMPLE_RATE


def record_pcm(seconds: int, source: str) -> np.ndarray:
    """Record at Parakeet's sample rate and return mono float32 samples."""
    command = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
        "-f", "pulse", "-i", source,
        "-t", str(seconds), "-ac", "1", "-ar", str(SAMPLE_RATE),
        "-c:a", "pcm_f32le", "-f", "f32le", "pipe:1",
    ]
    try:
        result = subprocess.run(command, capture_output=True, check=True, timeout=seconds + 10)
    except FileNotFoundError as error:
        raise RuntimeError("Microphone capture needs FFmpeg with PulseAudio input support.") from error
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"Microphone capture timed out for input {source!r}.") from error
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"Could not record from input {source!r}: {detail}") from error

    pcm = np.frombuffer(result.stdout, dtype="<f4").astype(np.float32, copy=False)
    if not pcm.size:
        raise RuntimeError(f"No audio received from input {source!r}.")
    return pcm
