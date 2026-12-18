# Project overview

Saylo is a voice assistant you talk to: it hears you, thinks, and talks back. It is built as three independent engines joined by plain data. Each engine was built and tested alone before any of them were connected.

## The pipeline

```text
          EARS                    BRAIN                      MOUTH
 ┌──────────────────┐    ┌──────────────────────┐    ┌──────────────────┐
 │ microphone / WAV │    │ chat LLM via         │    │ Kokoro server    │
 │ → 16 kHz floats  │──► │ Pydantic AI (Gemini, │──► │ text → 24 kHz    │──► speaker
 │ → Parakeet (STT) │text│ OpenAI, Ollama, echo)│text│ PCM → WAV        │
 └──────────────────┘    └──────────────────────┘    └──────────────────┘
   stt.py, microphone.py         llm.py                     tts.py
   runs in-process          runs over HTTPS / local     runs as a local HTTP
                                                        server (separate process)
```

Between the engines there is only **text**. That is why each engine can be swapped or tested alone. For example, `echo` replaces the LLM in tests.

Each part is chosen in settings (`SAYLO_STT_MODEL`, `SAYLO_STT_BACKEND`, `SAYLO_TTS_URL`, `SAYLO_LLM_MODEL`), with defaults that work on any computer. CPU is the baseline and a GPU is optional. See [setup](../setup.md) and [architecture](../architecture.md).

## What runs where

| Piece | Where it runs | How Saylo talks to it | Model file |
|---|---|---|---|
| STT (default Parakeet; any `transcribe-cpp` model) | inside the Saylo Python process, via `transcribe-cpp` (C++ native library), on CPU by default | function call with a NumPy array | chosen by `SAYLO_STT_MODEL`; default `parakeet-unified-en-0.6b` (697 MiB, Hugging Face cache) |
| LLM | a remote API (Gemini today) or a local server (Ollama) | Pydantic AI `Agent` → provider SDK, streamed | none locally (cloud) |
| TTS (Kokoro) | a separate local server (`SAYLO_TTS_URL`, default port 8880) | HTTP POST, raw PCM back | owned by the server, not by Saylo |

## Commands that work today

| Command | Milestone | What it does |
|---|---|---|
| `voice-agent transcribe FILE.wav [--model ID-or-PATH] [--backend cpu]` | 1 | WAV → text |
| `voice-agent listen --seconds 5 [--model …]` | 1 | microphone → text (Linux) |
| `voice-agent speak "text"` | 2 | text → `tmp/saylo-speech.wav` via Kokoro |
| `voice-agent ask "text"` | 3 | text → LLM → streamed text reply |
| `voice-agent models list` / `models download [ID]` | — | see and install STT models |

All commands run with `uv run --locked …`. Add `--env-file .env` for the LLM settings.

## Source layout

```text
src/voice_agent/
  cli.py          one argparse command per capability; turns errors into "voice-agent: …"
  stt.py          read_wav (decode, downmix, resample to 16 kHz), stt_backend, transcribe_pcm
  models.py       resolve_stt_model (catalogue ID or path), models list/download via the HF cache
  model_catalog.toml  tested STT models: pinned revision + SHA-256
  microphone.py   record_pcm via FFmpeg's PulseAudio input, kept in memory
  tts.py          synthesize_wav via Kokoro's /v1/audio/speech
  llm.py          stream_reply via Pydantic AI; model string or offline echo model
tests/            offline tests: synthetic audio, fake HTTP servers, no keys or models
docs/learning/    one writeup per tested milestone (this folder)
docs/reviewer-guide.md   per-milestone review checklist
docs/work-log.md         what was done in each session and why
```

## Two audio formats to keep in mind

- **Into Parakeet:** mono, 16,000 samples per second, 32-bit floats.
- **Out of Kokoro:** mono, 24,000 samples per second, 16-bit integers.

They differ because two different models were trained on different audio. Saylo converts explicitly and never just relabels samples.

## Where we are

Milestones 1–3 are done: ears, mouth, and brain each work alone. Milestone 4 connects them into one spoken conversation turn. See [progress.md](progress.md).
