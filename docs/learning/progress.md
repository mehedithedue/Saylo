# Saylo progress

Next milestone: Milestone 4 — Complete voice loop
Status: planned, awaiting approval; no code yet. See the [proposal](../work-log.md#2026-12-18--milestone-4-planned-complete-voice-loop-no-code-yet).

Milestone 3 is complete. `voice-agent ask` streams a real reply from Gemini through Pydantic AI; see [the LLM writeup](03-llm-integration.md).

Milestone 1 is complete. A stereo 44.1 kHz WAV and a five-second physical microphone recording both produced the expected transcript on CPU. See [the learning writeup](01-speech-to-text.md).

## Checklist

- [x] Milestone 1 — Speech-to-text
  - [x] Step 1: existing WAV → Parakeet → printed text.
  - [x] Step 2: command → microphone → the same transcribe function → text on screen. The [writeup](01-speech-to-text.md#step-2-microphone-to-text) records both input checks.
- [x] Milestone 2 — Text-to-speech. Kokoro Lite generated a valid 24 kHz WAV on CPU, and Parakeet recognized the expected sentence. See [the learning writeup](02-text-to-speech.md).
- [x] Milestone 3 — LLM integration. Pydantic AI with a model string (`google:…`, `openai:…`, `ollama:…`) plus an offline `echo` model; verified with Gemini (`gemini-4-hydrogen`). See [the learning writeup](03-llm-integration.md).
- [x] Foundation — configurable models and any-hardware support. STT model (catalogue ID or file), compute backend (CPU default), TTS server/voice and LLM all come from settings; `models list` / `models download` install the default. See [the writeup](models-and-hardware.md).
- [ ] Milestone 4 — Complete voice loop (`docs/learning/04-complete-voice-loop.md`)
- [ ] Milestone 5 — Minimal interface (`docs/learning/05-user-interface.md`)
- [ ] Milestone 6 — Conversation behavior (`docs/learning/06-conversation-behavior.md`)
- [ ] Milestone 7 — Future expansion (`docs/learning/07-future-expansion.md`)

Start learning from the [learning path](README.md). The project map is [00-project-overview.md](00-project-overview.md). Session-by-session decisions are in [../work-log.md](../work-log.md); review checklists in [../reviewer-guide.md](../reviewer-guide.md).

## Notes

- Saylo targets any computer: CPU is the baseline and a GPU is optional. See [setup](../setup.md) for requirements and [architecture](../architecture.md) for how models are chosen.
- Keep notes about your own machine in `docs/learning/machine-notes.local.md` (gitignored), not here.
