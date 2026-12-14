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

Milestone 1, Step 1 is not started. A WAV file will go in, and Parakeet will print the words. The microphone is Step 2, after that.

The program does not transcribe, talk, or call an LLM yet. Progress is in [docs/learning/progress.md](docs/learning/progress.md).

## Technology preferences

- Speech-to-text: Parakeet
- Text-to-speech: Kokoro
- LLM: configurable, starting with one working provider
- Execution: local where practical
- Hardware: CPU is the baseline

## Learning philosophy

Work in small steps that can be tested on their own. A finished step has working code, a real run or test, a short learning note, a simple data-flow diagram, and the command to run it. Later milestones wait until the current one is done.

## Run the scaffold

```bash
uv run pytest
uv run voice-agent
```

`voice-agent` prints that the Saylo scaffold is ready. It does not transcribe yet.

Learning writeups are added under [docs/learning/](docs/learning/) after each step is tested. None are written yet.

To prepare the next step in Cursor, run `/start-milestone`.
