"""Play a WAV file on the default speaker with FFmpeg's ffplay."""

from pathlib import Path
import subprocess


def play_wav(path: Path) -> None:
    """Play the file and return when it has finished."""
    command = ["ffplay", "-nodisp", "-autoexit", "-hide_banner", "-loglevel", "error", str(path)]
    try:
        result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True)
    except FileNotFoundError as error:
        raise RuntimeError(f"Playback needs ffplay, which comes with FFmpeg. The reply is saved in {path}.") from error
    # ffplay can exit with 0 even when it found no audio device, so check its messages too.
    detail = result.stderr.decode(errors="replace").strip()
    if result.returncode or detail:
        raise RuntimeError(f"Could not play {path}: {detail or f'ffplay exit code {result.returncode}'}")
