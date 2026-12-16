# Saylo — A Local-First AI Voice Assistant

A modular, local-first AI voice assistant built with Parakeet, Kokoro, and LLMs. Built one milestone at a time, with a focus on understanding voice engineering from the fundamentals.

Your voice. Your AI. Your Saylo.

Saylo lets you speak naturally and hear a spoken reply.

```text
Microphone → speech-to-text → LLM → text-to-speech → speaker
```

## Purpose

Saylo is the assistant, and it is also a learning project. Each step should make the data flow understandable: what the piece is, why it is there, and how to tell when it failed.

## Current scope

Saylo transcribes WAV files and Linux microphone recordings locally with Parakeet on CPU. It can also turn typed text into a WAV through the local Kokoro server. The next milestone adds an LLM that takes and returns text. Progress is in [docs/learning/progress.md](docs/learning/progress.md).

## Technology preferences

- Speech-to-text: Parakeet
- Text-to-speech: Kokoro
- LLM: configurable, starting with one working provider
- Execution: local where practical
- Hardware: CPU is the baseline

## Learning philosophy

Work in small steps that can be tested on their own. A finished step has working code, a real run or test, a short learning note, a simple data-flow diagram, and the command to run it. Later milestones wait until the current one is done.

## Transcribe a WAV file

```bash
uv run --locked voice-agent transcribe sample.wav --model "/path/to/parakeet-unified-en-0.6b-Q8_0.gguf"
uv run --locked python -m pytest
```

Pass the path to your existing Parakeet GGUF. The [speech-to-text walkthrough](docs/learning/01-speech-to-text.md) shows how to reproduce the tested run.

Generated audio and other project scratch files belong in `tmp/`, which is ignored by Git. Run tests from the project root. Pytest recreates `tmp/pytest/` on each run.

## Transcribe from your microphone on Linux

Run this in your desktop terminal with FFmpeg and a PulseAudio-compatible audio server, such as PipeWire with its PulseAudio service. Speak after the prompt. The capture stays in memory.

```bash
uv run --locked voice-agent listen --seconds 5 --model "/path/to/parakeet-unified-en-0.6b-Q8_0.gguf"
```

To use a different input, list the available sources with `pactl list short sources` and pass its source name with `--source`.

## Turn text into speech with Kokoro

With your local Kokoro HTTP server running on port 8880, run this from the Saylo project root:

```bash
uv run --locked voice-agent speak "The kitchen light is on."
```

Open `tmp/saylo-speech.wav` to hear the result. Use `--server` for a different URL or `--output` for a different WAV path. See [the text-to-speech walkthrough](docs/learning/02-text-to-speech.md).

## Cursor learning commands

| Command | Purpose |
|---------|---------|
| `/start-milestone` | Explain the next step, then stop before code |
| `/test-step` | Run and report verification for the current step |
| `/document-step` | Write the learning doc after a successful run |
| `/check-progress` | Audit tracker vs real files |

Details: [`.cursor/README.md`](.cursor/README.md).
