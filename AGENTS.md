# Saylo

**Saylo** is a local-first, modular, open-source voice assistant, built as a hands-on engineering learning project.

Tagline: Your voice. Your AI. Your Saylo.

```text
Microphone → STT → LLM → TTS → Speaker
```

## Principles

- **Runs on any computer.** CPU is the baseline. An old laptop without a GPU must work. A GPU is an opt-in speed-up (`SAYLO_STT_BACKEND=auto`), never a requirement. Do not assume a GPU, and do not add PyTorch.
- **Every model is replaceable.** Users choose their own STT model, TTS server, and LLM through settings (`.env` / environment variables / CLI flags). Code must not hard-code a model, a path, or a provider.
- **Sensible defaults for beginners.** Each piece has a default that works out of the box:
  - STT: `parakeet-unified-en-0.6b`, installed with `voice-agent models download`.
  - TTS: a local Kokoro-compatible server on `http://127.0.0.1:8880`.
  - LLM: the offline `echo` model until the user sets `SAYLO_LLM_MODEL`.
- **Prefer maintained libraries over hand-written plumbing.** Current choices: `transcribe-cpp` for STT (one engine for Parakeet, Whisper, Moonshine… GGUF models), Pydantic AI for LLMs, `huggingface_hub` for model downloads into the shared cache.
- **Nothing machine-specific in the repository.** No `/home/...` paths, API keys, audio, or model weights. Personal paths belong in `.env` (gitignored).
- **Never download silently.** Downloads happen only on an explicit command, after showing size, source, and license.

The product name is Saylo. The Python package is still `voice_agent`, and the command is still `voice-agent`. Do not rename those as a branding change.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `SAYLO_STT_MODEL` | `parakeet-unified-en-0.6b` | Catalogue ID or a path to a model file |
| `SAYLO_STT_BACKEND` | `cpu` | `cpu`, `auto`, `vulkan`, `metal`, `cuda`, `rocm`, `cpu_accel` |
| `SAYLO_TTS_URL` | `http://127.0.0.1:8880` | Kokoro-compatible TTS server |
| `SAYLO_TTS_VOICE` | `af_heart` | Voice ID on that server |
| `SAYLO_LLM_MODEL` | `echo` | Pydantic AI model string, e.g. `google:…`, `openai:…`, `ollama:…` |

Provider keys use the provider's own variable (`GOOGLE_API_KEY`, `OPENAI_API_KEY`, …). See `.env.example`. Supported models live in `src/voice_agent/model_catalog.toml`. Add a model there only after testing it.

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

This file is the single source of instructions for every coding agent. Claude Code, Codex, Cursor, and others read `AGENTS.md` directly, so do not add a `CLAUDE.md` copy.

- Skills (Agent Skills format, shared by all agents): `.agents/skills/`
  - Saylo's own skills are named `saylo-*` and committed. Claude Code reads them through symlinks in `.claude/skills/`.
  - Third-party skills are dependencies pinned in `skills-lock.json` and not committed. Restore them with `npx skills install` (Node 22.2+).
- Mentor workflow: `.agents/skills/saylo-voice-learning/SKILL.md`
- Cursor-only rules: `.cursor/rules/`
- Progress tracker: `docs/learning/progress.md`
- Learning writeups: `docs/learning/`. Create each file only after that step has been tested.
- Reviewer checklist: `docs/reviewer-guide.md`. Decision log: `docs/work-log.md`.
- Short concept notes: `docs/learning-notes.md`

### Skill commands

| Command | Purpose |
|---------|---------|
| `/saylo-start-milestone` | Explain the next step, then stop before code |
| `/saylo-test-step` | Run and report verification for the current step |
| `/saylo-document-step` | Write the learning doc after a successful run |
| `/saylo-check-progress` | Audit tracker vs real files |

## Guardrails

Explain a step and wait for approval before coding. Test what you claim. Do not commit `.venv/`, `.env`, API keys, audio, or model weights. Commit only when asked. Do not modify the separate Kokoro server project from this repository.
