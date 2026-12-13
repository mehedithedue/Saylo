# Voice Agent Harness

A small, local, streaming voice-agent / call-center harness for learning real-time audio pipelines, turn detection, and barge-in.

```text
Mic (16 kHz) -> Silero VAD -> Parakeet STT -> LLM stream -> Sentence chunker -> Kokoro TTS (24 kHz PCM) -> Speaker
                    |                                                                                       |
                    +----------------------- barge-in (speech onset cancels LLM + TTS + speaker) -----------+
```

## Existing local resources reused

- **TTS:** [`read-me-kokoro`](../read-me-kokoro) HTTP server at `http://127.0.0.1:8880` (24 kHz raw PCM streaming + disconnect cancellation).
- **STT:** Parakeet GGUF (`parakeet-unified-en-0.6b-Q8_0.gguf`) via `transcribe-cpp` (`libtranscribe.so.0.6`).
- **VAD:** Silero VAD GGUF (`/usr/lib/Handy/resources/models/silero-vad-v6.2-F32.gguf`).

## Prerequisites

Start the Kokoro TTS server from `~/projects/read-me-kokoro`:

```bash
cd ~/projects/read-me-kokoro
./kokoro-reader start --engine lite
```

## Quick start (once built via `PLAN.md`)

```bash
uv run pytest
uv run voice-agent --llm echo
```

See [PLAN.md](PLAN.md) for the step-by-step build plan.
