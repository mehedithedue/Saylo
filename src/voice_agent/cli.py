"""Command-line entry point for Saylo."""

import argparse
from pathlib import Path
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Saylo local voice assistant")
    commands = parser.add_subparsers(dest="command")
    transcribe = commands.add_parser("transcribe", help="Transcribe a WAV file on CPU")
    transcribe.add_argument("wav", type=Path, help="WAV file to transcribe")
    transcribe.add_argument("--model", type=Path, required=True, help="Parakeet GGUF path")
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0

    try:
        from voice_agent.stt import read_wav, transcribe_pcm

        if not args.model.is_file():
            raise FileNotFoundError(f"Model file does not exist: {args.model}")
        print(transcribe_pcm(read_wav(args.wav), args.model))
    except (ImportError, OSError, ValueError, RuntimeError) as error:
        print(f"voice-agent: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
