# Saylo progress

Current step: Milestone 1, Step 1 — WAV file to text
Status: not started

The learning workflow files exist. Application code is still the scaffold. Do not start Step 1 until the user approves that experiment.

## Checklist

- [ ] Milestone 1 — Speech-to-text
  - [ ] Step 1: existing WAV → Parakeet → printed text. Document `docs/learning/01-speech-to-text.md` before Step 2.
  - [ ] Step 2: command or button → microphone → the same transcribe function → text on screen. Extend `01-speech-to-text.md`.
- [ ] Milestone 2 — Text-to-speech (`docs/learning/02-text-to-speech.md`)
- [ ] Milestone 3 — LLM integration (`docs/learning/03-llm-integration.md`)
- [ ] Milestone 4 — Complete voice loop (`docs/learning/04-complete-voice-loop.md`)
- [ ] Milestone 5 — Minimal interface (`docs/learning/05-user-interface.md`)
- [ ] Milestone 6 — Conversation behavior (`docs/learning/06-conversation-behavior.md`)
- [ ] Milestone 7 — Future expansion (`docs/learning/07-future-expansion.md`)

`docs/learning/00-project-overview.md` is written when the first tested step needs the project map, not before.

## Machine notes

Checked 2026-12-13. Verify again before coding.

- Python 3.12 and `uv` are installed. The project venv has the scaffold and pytest. `transcribe-cpp` is not installed in that venv yet.
- PyPI has `transcribe-cpp` 0.6.0 and a Linux x86_64 native wheel. Import name: `transcribe_cpp`.
- A Parakeet GGUF is already in the local Hugging Face cache: `parakeet-unified-en-0.6b-Q8_0.gguf` (about 698 MiB) from `handy-computer/parakeet-unified-en-0.6b-gguf`. Pass that path in; do not hard-code it.
- Kokoro model files are on disk. Nothing was listening on `http://127.0.0.1:8880`. That belongs to Milestone 2.
- This machine has an NVIDIA T500. The first run still uses CPU.
