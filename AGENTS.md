# Saylo

**Saylo** is a local-first, modular AI voice assistant, built as a hands-on engineering learning project.

Tagline: Your voice. Your AI. Your Saylo.

```text
Microphone → STT → LLM → TTS → Speaker
```

Speech-to-text is Parakeet through `transcribe-cpp`. Text-to-speech is the existing Kokoro HTTP server. The LLM provider stays configurable. Prefer local processing where practical. CPU is the baseline. Do not edit `~/projects/read-me-kokoro`, and do not add PyTorch.

The product name is Saylo. The Python package is still `voice_agent`, and the current command is still `voice-agent`. Do not rename those as a branding change.

## Milestones

1. Speech-to-text. Step 1: WAV file to text. Step 2: microphone to the same transcriber.
2. Text-to-speech.
3. LLM integration, separate from audio.
4. Connect STT, LLM, and TTS.
5. A minimal interface.
6. Conversation behavior: history, listening, VAD, latency, barge-in.
7. Later options: more providers, RAG, MCP, tools.

`PLAN.md` is the later architecture reference. Follow `docs/learning/progress.md` for what to build now.

## Where the instructions live

- Mentor skill: `.cursor/skills/voice-learning/SKILL.md`
- Codex mentor skill: `$saylo-voice-learning`. Use it for milestone work and the same explain, verify, document, and audit requests.
- Always-on rule: `.cursor/rules/learning-journey.mdc`
- Python edit rule: `.cursor/rules/python-scaffold.mdc`
- Agentic map: `.cursor/README.md`
- Progress tracker: `docs/learning/progress.md`
- Learning writeups: `docs/learning/` — create each file only after that step has been tested
- Short concept notes: `docs/learning-notes.md`

### Slash commands

| Command | Purpose |
|---------|---------|
| `/start-milestone` | Explain the next step, then stop before code |
| `/test-step` | Run and report verification for the current step |
| `/document-step` | Write the learning doc after a successful run |
| `/check-progress` | Audit tracker vs real files |

## Guardrails

Explain a step and wait for approval before coding. Test what you claim. Do not commit `.venv/`, `.env`, API keys, audio, or model weights. Commit only when asked.
