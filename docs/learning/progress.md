# Saylo progress

Next step: Milestone 1, Step 2 — microphone to text
Status: awaiting approval

Step 1 passed a CPU run using a stereo 44.1 kHz WAV and the cached Parakeet model. See [the learning writeup](01-speech-to-text.md).

## Checklist

- [ ] Milestone 1 — Speech-to-text
  - [x] Step 1: existing WAV → Parakeet → printed text.
  - [ ] Step 2: command or button → microphone → the same transcribe function → text on screen. Extend `01-speech-to-text.md`.
- [ ] Milestone 2 — Text-to-speech (`docs/learning/02-text-to-speech.md`)
- [ ] Milestone 3 — LLM integration (`docs/learning/03-llm-integration.md`)
- [ ] Milestone 4 — Complete voice loop (`docs/learning/04-complete-voice-loop.md`)
- [ ] Milestone 5 — Minimal interface (`docs/learning/05-user-interface.md`)
- [ ] Milestone 6 — Conversation behavior (`docs/learning/06-conversation-behavior.md`)
- [ ] Milestone 7 — Future expansion (`docs/learning/07-future-expansion.md`)

`docs/learning/00-project-overview.md` is written when the first tested step needs the project map, not before.

## Machine notes

Checked 2026-12-13 (re-verified same day). Verify again before coding.

- Step 1 verified on Python 3.12 with `transcribe-cpp` 0.6.0 and its matching native package. Import name: `transcribe_cpp`. The locked test suite passed.
- Parakeet GGUF is in the Hugging Face cache under `handy-computer/parakeet-unified-en-0.6b-gguf` (`parakeet-unified-en-0.6b-Q8_0.gguf`, ~698 MiB). Pass that path in; do not hard-code it.
- Kokoro ONNX + voices exist under `~/.local/share/kokoro-reader/models/onnx/`. Nothing listening on `http://127.0.0.1:8880`. Milestone 2.
- This machine has an NVIDIA T500. First STT run still uses CPU.
