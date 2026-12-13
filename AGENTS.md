# AGENTS.md

Instructions for AI coding agents and humans working on `voice-agent-harness`.

## Project goal

A small, local, streaming voice-agent / call-center harness for learning:

`Mic + Silero VAD -> Parakeet STT -> LLM (echo / API / CLI) -> Kokoro TTS streaming -> Speaker playback with barge-in`

It reuses the local models already installed on this machine (Handy's Parakeet GGUF + Silero VAD GGUF, and `read-me-kokoro` over HTTP on `http://127.0.0.1:8880`) without modifying `~/projects/read-me-kokoro`.

## Working rules

1. **Follow `PLAN.md` one step at a time.** Finish, test, commit, then stop and report before starting the next step.
2. **Never break or edit `~/projects/read-me-kokoro`.** Talk to Kokoro strictly via its HTTP API (`http://127.0.0.1:8880`).
3. **No PyTorch.** Keep inference on GGML (`transcribe-cpp`) and ONNX Runtime (via Kokoro server, or `onnxruntime` / `sherpa-onnx` only if `transcribe-cpp` fails).
4. **Never write audio to disk** in the runtime pipeline. All PCM flows through memory queues and streams.
5. **Test every step** with `uv run pytest` (pure logic / mocked streams) plus a real hardware or server smoke test where noted in `PLAN.md`.
6. **Conventional Commits** (`feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`), one logical change per commit.
7. **Never commit** `.venv/`, `.env`, API keys, audio files, or model weights.
8. **Update `docs/learning-notes.md`** with one plain-English sentence per new concept at the end of each step.

## Checkpoint format

At the end of each step:
- Done (what was built and which files changed)
- How to verify it yourself (exact command)
- Concept learned (one sentence, also added to `docs/learning-notes.md`)
- Next step
