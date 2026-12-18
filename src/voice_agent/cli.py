"""Command-line entry point for Saylo."""

import argparse
from pathlib import Path
import sys
from time import perf_counter


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Saylo local voice assistant",
        epilog="Settings can also come from environment variables; see .env.example.",
    )
    commands = parser.add_subparsers(dest="command")

    transcribe = commands.add_parser("transcribe", help="Transcribe a WAV file")
    transcribe.add_argument("wav", type=Path, help="WAV file to transcribe")
    listen = commands.add_parser("listen", help="Record one utterance on Linux and transcribe it")
    talk = commands.add_parser("talk", help="Speak once and hear the LLM's reply (Linux)")
    for command in (listen, talk):
        command.add_argument(
            "--seconds", type=int, choices=range(1, 31), metavar="1-30", default=5,
            help="recording duration in seconds (default: 5)",
        )
        command.add_argument("--source", default="default", help="PulseAudio input name")
    for command in (transcribe, listen, talk):
        command.add_argument(
            "--model", help="STT model: catalogue ID or path to a model file (env: SAYLO_STT_MODEL)",
        )
        command.add_argument(
            "--backend", help="cpu (default), auto, vulkan, metal, cuda… (env: SAYLO_STT_BACKEND)",
        )

    speak = commands.add_parser("speak", help="Turn text into a WAV file with a Kokoro server")
    speak.add_argument("text", help="text to synthesize")
    for command, output in ((speak, "tmp/saylo-speech.wav"), (talk, "tmp/saylo-reply.wav")):
        command.add_argument(
            "--output", type=Path, default=Path(output), help=f"WAV output path (default: {output})",
        )
        command.add_argument("--server", help="TTS server URL (env: SAYLO_TTS_URL, default http://127.0.0.1:8880)")
        command.add_argument("--voice", help="voice ID (env: SAYLO_TTS_VOICE, default af_heart)")

    ask = commands.add_parser("ask", help="Send typed text to the LLM and print the reply")
    ask.add_argument("text", help="question or message for the LLM")
    for command in (ask, talk):
        command.add_argument(
            "--llm", help='Pydantic AI model, e.g. "google:gemini-…" or "echo" (env: SAYLO_LLM_MODEL)',
        )

    models = commands.add_parser("models", help="List or download speech-to-text models")
    model_commands = models.add_subparsers(dest="models_command", required=True)
    model_commands.add_parser("list", help="Show catalogue models and whether they are downloaded")
    download = model_commands.add_parser("download", help="Download a catalogue model (default: the recommended one)")
    download.add_argument("id", nargs="?", help="catalogue ID (default: the catalogue default)")
    download.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0

    try:
        if args.command == "ask":
            return run_ask(args)
        if args.command == "speak":
            return run_speak(args)
        if args.command == "talk":
            return run_talk(args)
        if args.command == "models":
            return run_models(args)
        return run_transcription(args)
    except (ImportError, OSError, ValueError, RuntimeError) as error:
        print(f"voice-agent: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nvoice-agent: cancelled", file=sys.stderr)
        return 130  # the conventional exit code for Ctrl+C


def run_ask(args: argparse.Namespace) -> int:
    from voice_agent.llm import stream_reply

    for piece in stream_reply(args.text, args.llm):
        print(piece, end="", flush=True)
    print()
    return 0


def run_speak(args: argparse.Namespace) -> int:
    from voice_agent.tts import synthesize_wav, tts_settings

    server, voice = tts_settings(args.server, args.voice)
    synthesize_wav(args.text, args.output, server, voice)
    print(f"Wrote {args.output}")
    return 0


def run_transcription(args: argparse.Namespace) -> int:
    from voice_agent.models import resolve_stt_model
    from voice_agent.stt import read_wav, stt_backend, transcribe_pcm

    model = resolve_stt_model(args.model)
    backend = stt_backend(args.backend)
    if args.command == "listen":
        from voice_agent.microphone import record_pcm

        print(f"Recording for {args.seconds} seconds. Speak now.", file=sys.stderr, flush=True)
        pcm = record_pcm(args.seconds, args.source)
    else:
        pcm = read_wav(args.wav)
    print(transcribe_pcm(pcm, model, backend))
    return 0


def run_talk(args: argparse.Namespace) -> int:
    """One spoken turn: microphone → STT → LLM → TTS → speaker."""
    from voice_agent.llm import stream_reply
    from voice_agent.microphone import record_pcm
    from voice_agent.models import resolve_stt_model
    from voice_agent.playback import play_wav
    from voice_agent.stt import stt_backend, transcribe_pcm
    from voice_agent.tts import synthesize_wav, tts_settings

    # Check the settings first, so a mistake shows up before the user speaks.
    model = resolve_stt_model(args.model)
    backend = stt_backend(args.backend)
    server, voice = tts_settings(args.server, args.voice)

    print(f"Recording for {args.seconds} seconds. Speak now.", file=sys.stderr, flush=True)
    pcm = record_pcm(args.seconds, args.source)

    recorded = perf_counter()
    user_text = transcribe_pcm(pcm, model, backend).strip()
    if not user_text:
        raise RuntimeError("No speech was recognized; try again closer to the microphone.")
    print(f"You:   {user_text}", flush=True)

    heard = perf_counter()
    reply = ""
    print("Saylo: ", end="", flush=True)
    try:
        for piece in stream_reply(user_text, args.llm):
            reply += piece
            print(piece, end="", flush=True)
    finally:
        print(flush=True)
    if not reply.strip():
        raise RuntimeError("The LLM returned an empty reply.")

    answered = perf_counter()
    synthesize_wav(reply, args.output, server, voice)
    ready = perf_counter()
    print(
        f"STT {heard - recorded:.1f}s, LLM {answered - heard:.1f}s, "
        f"TTS {ready - answered:.1f}s, total wait {ready - recorded:.1f}s",
        file=sys.stderr, flush=True,
    )
    play_wav(args.output)
    return 0


def run_models(args: argparse.Namespace) -> int:
    from voice_agent.models import cached_path, download, load_catalog

    default_id, catalog = load_catalog()
    if args.models_command == "list":
        for model in catalog.values():
            path = cached_path(model)
            marker = " (default)" if model.id == default_id else ""
            status = f"downloaded: {path}" if path else f"not downloaded, {model.size_mib} MiB"
            print(f"{model.id}{marker}\n  {model.name}; languages: {', '.join(model.languages)}\n  {status}")
        return 0

    model_id = args.id or default_id
    if model_id not in catalog:
        raise ValueError(f"Unknown model {model_id!r}. Run: voice-agent models list")
    model = catalog[model_id]
    existing = cached_path(model)
    if existing:
        print(f"Already downloaded: {existing}")
        return 0
    print(
        f"{model.name}\n"
        f"  size:    {model.size_mib} MiB\n"
        f"  source:  https://huggingface.co/{model.repo_id} (revision {model.revision[:12]})\n"
        f"  license: {model.license} — {model.license_url}"
    )
    if not args.yes:
        if not sys.stdin.isatty():
            raise RuntimeError("Not downloading without confirmation; re-run with --yes.")
        if input("Download it into the Hugging Face cache? [y/N] ").strip().lower() not in {"y", "yes"}:
            print("Cancelled.")
            return 1
    print(f"Downloaded and verified: {download(model)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
