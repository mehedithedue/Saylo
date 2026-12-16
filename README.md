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

Milestone 1, Step 1 is complete. Saylo transcribes a WAV file locally with Parakeet on CPU. The next step is microphone input. Progress is in [docs/learning/progress.md](docs/learning/progress.md).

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

## Cursor learning commands

| Command | Purpose |
|---------|---------|
| `/start-milestone` | Explain the next step, then stop before code |
| `/test-step` | Run and report verification for the current step |
| `/document-step` | Write the learning doc after a successful run |
| `/check-progress` | Audit tracker vs real files |

Details: [`.cursor/README.md`](.cursor/README.md).
