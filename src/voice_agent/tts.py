"""Request speech from a Kokoro-compatible TTS server and save it as a WAV file."""

from http.client import HTTPException
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import wave

SAMPLE_RATE = 24_000
SAMPLE_WIDTH = 2
DEFAULT_URL = "http://127.0.0.1:8880"
DEFAULT_VOICE = "af_heart"


def tts_settings(server: str | None = None, voice: str | None = None) -> tuple[str, str]:
    """Server URL and voice: flags, else SAYLO_TTS_URL / SAYLO_TTS_VOICE, else Kokoro defaults.

    The server must speak Kokoro's API (kokoro-reader or Kokoro-FastAPI): POST
    /v1/audio/speech returning mono 24 kHz 16-bit PCM. Another TTS engine would
    need its own function next to synthesize_wav.
    """
    return (
        server or os.environ.get("SAYLO_TTS_URL") or DEFAULT_URL,
        voice or os.environ.get("SAYLO_TTS_VOICE") or DEFAULT_VOICE,
    )


def synthesize_wav(text: str, output: Path, server: str, voice: str) -> None:
    """Synthesize text through the Kokoro HTTP API and save mono 16-bit PCM."""
    if not text.strip():
        raise ValueError("Enter some text for Kokoro to speak.")

    request = Request(
        f"{server.rstrip('/')}/v1/audio/speech",
        data=json.dumps({
            "model": "kokoro",
            "input": text,
            "voice": voice,
            "response_format": "pcm",
            "stream": False,
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            if response.headers.get_content_type() != "audio/pcm":
                raise RuntimeError("Kokoro returned an unexpected audio format.")
            pcm = response.read()
    except HTTPError as error:
        error.close()
        raise RuntimeError(f"Kokoro returned HTTP {error.code} ({error.reason}).") from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"Could not reach Kokoro at {server}: {error}") from error
    except HTTPException as error:
        raise RuntimeError(f"Could not read Kokoro's audio response: {error}") from error

    if not pcm or len(pcm) % SAMPLE_WIDTH:
        raise RuntimeError("Kokoro returned empty or incomplete PCM.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(SAMPLE_WIDTH)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm)
