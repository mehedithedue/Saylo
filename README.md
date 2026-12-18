# Saylo — A Local-First AI Voice Assistant

Your voice. Your AI. Your Saylo.

Saylo lets you speak naturally and hear a spoken reply:

```text
Microphone → speech-to-text → LLM → text-to-speech → speaker
```

- **Runs on any computer.** An old laptop or a new desktop. CPU only by default, with a GPU as an optional speed-up.
- **Bring your own models.** Choose the speech-to-text model, the text-to-speech server, and the LLM in settings, or use the defaults.
- **Local first.** Speech recognition and speech synthesis run on your machine. The LLM can be local (Ollama) or a cloud provider.

It is also a learning project: each milestone is built in small, tested steps and explained in [`docs/learning/`](docs/learning/).

## Quick start

```bash
uv sync --locked
uv run --locked voice-agent models download          # recommended STT model (asks first)
uv run --locked voice-agent transcribe recording.wav  # speech → text
uv run --locked voice-agent ask "Hello"               # text → LLM → text (offline echo by default)
uv run --locked voice-agent speak "Hello"             # text → speech, needs a Kokoro server
```

Full instructions, including the TTS server, a real LLM, using your own model files, and GPU options, are in **[docs/setup.md](docs/setup.md)**.

## What works today

| Command | What it does |
|---|---|
| `voice-agent transcribe FILE.wav` | WAV → text |
| `voice-agent listen --seconds 5` | Microphone → text (Linux, PulseAudio/PipeWire) |
| `voice-agent speak "text"` | Text → `tmp/saylo-speech.wav` through a Kokoro-compatible server |
| `voice-agent ask "text"` | Text → LLM → streamed reply |
| `voice-agent models list` / `download` | See and install speech-to-text models |

Next milestone: connect all three into one spoken conversation turn. Progress is tracked in [docs/learning/progress.md](docs/learning/progress.md).

## Settings

Copy [`.env.example`](.env.example) to `.env` and run commands with `uv run --env-file .env …`. Every setting has a default.

| Variable | Default |
|---|---|
| `SAYLO_STT_MODEL` | `parakeet-unified-en-0.6b` (catalogue ID or a file path) |
| `SAYLO_STT_BACKEND` | `cpu` (`auto` to use a GPU when available) |
| `SAYLO_TTS_URL` / `SAYLO_TTS_VOICE` | `http://127.0.0.1:8880` / `af_heart` |
| `SAYLO_LLM_MODEL` | `echo` (e.g. `google:…`, `openai:…`, `ollama:…`) |

## Technology

| Part | Default | Built on |
|---|---|---|
| Speech-to-text | Parakeet Unified EN 0.6B | [transcribe.cpp](https://github.com/handy-computer/transcribe.cpp), which also runs Whisper, Moonshine, and other GGUF models |
| Text-to-speech | Kokoro 82M | A Kokoro HTTP server ([kokoro-reader](https://github.com/mehedithedue/read-me-kokoro) or [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI)) |
| LLM | offline `echo` | [Pydantic AI](https://pydantic.dev/pydantic-ai) |
| Model downloads | — | [huggingface_hub](https://huggingface.co/docs/huggingface_hub) shared cache, pinned revisions, SHA-256 checks |

## Documentation

- [docs/setup.md](docs/setup.md): install, settings, hardware, troubleshooting
- [docs/architecture.md](docs/architecture.md): how models are chosen, and how to add Whisper, another engine, or a provider
- [docs/learning/](docs/learning/): step-by-step learning writeups ([project overview](docs/learning/00-project-overview.md))
- [docs/reviewer-guide.md](docs/reviewer-guide.md): what to check when reviewing changes
- [docs/work-log.md](docs/work-log.md): decisions and why they were made

## Development

```bash
uv run --locked python -m pytest     # offline: no models, network, GPU, or API keys needed
```

Scratch files and generated audio go in `tmp/` (gitignored). Never commit `.env`, keys, audio, or model weights.

### Working with coding agents

[`AGENTS.md`](AGENTS.md) is the single instruction file for Claude Code, Codex, Cursor, and other agents. Saylo's own agent skills (`saylo-*`) live in `.agents/skills/`. Third-party skills are pinned in `skills-lock.json`. Restore them with `npx skills install` (Node 22.2+).

| Command | Purpose |
|---------|---------|
| `/saylo-start-milestone` | Explain the next step, then stop before code |
| `/saylo-test-step` | Run and report verification for the current step |
| `/saylo-document-step` | Write the learning doc after a successful run |
| `/saylo-check-progress` | Audit the tracker against the real files |
