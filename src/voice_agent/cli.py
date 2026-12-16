"""Command-line entry point for Saylo."""

import argparse
from pathlib import Path
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Saylo local voice assistant")
    commands = parser.add_subparsers(dest="command")
    transcribe = commands.add_parser("transcribe", help="Transcribe a WAV file on CPU")
    transcribe.add_argument("wav", type=Path, help="WAV file to transcribe")
    listen = commands.add_parser("listen", help="Record one utterance on Linux")
    listen.add_argument(
        "--seconds", type=int, choices=range(1, 31), metavar="1-30", default=5,
        help="recording duration in seconds (default: 5)",
    )
    listen.add_argument("--source", default="default", help="PulseAudio input name")
    for command in (transcribe, listen):
        command.add_argument("--model", type=Path, required=True, help="Parakeet GGUF path")
    speak = commands.add_parser("speak", help="Turn text into a WAV file with Kokoro")
    speak.add_argument("text", help="text to synthesize")
    speak.add_argument(
        "--output", type=Path, default=Path("tmp/saylo-speech.wav"),
        help="WAV output path (default: tmp/saylo-speech.wav)",
    )
    speak.add_argument("--server", default="http://127.0.0.1:8880", help="Kokoro server URL")
    speak.add_argument("--voice", default="af_heart", help="Kokoro voice (default: af_heart)")
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0

    try:
        if args.command == "speak":
            from voice_agent.tts import synthesize_wav

            synthesize_wav(args.text, args.output, args.server, args.voice)
            print(f"Wrote {args.output}")
            return 0

        from voice_agent.stt import read_wav, transcribe_pcm

        if not args.model.is_file():
            raise FileNotFoundError(f"Model file does not exist: {args.model}")
        if args.command == "listen":
            from voice_agent.microphone import record_pcm

            print(f"Recording for {args.seconds} seconds. Speak now.", file=sys.stderr, flush=True)
            pcm = record_pcm(args.seconds, args.source)
        else:
            pcm = read_wav(args.wav)
        print(transcribe_pcm(pcm, args.model))
    except (ImportError, OSError, ValueError, RuntimeError) as error:
        print(f"voice-agent: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
