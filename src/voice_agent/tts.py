"""Request speech from Kokoro and wrap the PCM response in a WAV file."""

from http.client import HTTPException
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import wave

SAMPLE_RATE = 24_000
SAMPLE_WIDTH = 2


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
