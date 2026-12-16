# Saylo progress

Next milestone: Milestone 3 — LLM integration
Status: awaiting approval

Milestone 1 is complete. A stereo 44.1 kHz WAV and a five-second physical microphone recording both produced the expected transcript on CPU. See [the learning writeup](01-speech-to-text.md).

## Checklist

- [x] Milestone 1 — Speech-to-text
  - [x] Step 1: existing WAV → Parakeet → printed text.
  - [x] Step 2: command → microphone → the same transcribe function → text on screen. The [writeup](01-speech-to-text.md#step-2-microphone-to-text) records both input checks.
- [x] Milestone 2 — Text-to-speech. Kokoro Lite generated a valid 24 kHz WAV on CPU, and Parakeet recognized the expected sentence. See [the learning writeup](02-text-to-speech.md).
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
- Kokoro ONNX and voices exist under `~/.local/share/kokoro-reader/models/onnx/`. Milestone 2 used a temporary Kokoro Lite 2.0.0 server on CPU with FP32 weights.
- This machine has an NVIDIA T500. First STT run still uses CPU.
