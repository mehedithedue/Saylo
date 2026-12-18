# Architecture: how Saylo chooses its models

Saylo is three replaceable parts joined by plain text. This page explains how each part is chosen today and where future options plug in. Read it before adding a model, an engine, or a provider. The long-term vision is in [`PLAN.md`](../PLAN.md). This page describes what exists now.

```text
 settings (.env / env vars / CLI flags)
        │
        ▼
┌──────────────────┐  text  ┌──────────────────┐  text  ┌──────────────────┐
│ STT              │ ─────► │ LLM              │ ─────► │ TTS              │
│ models.py        │        │ llm.py           │        │ tts.py           │
│  resolve model   │        │  Pydantic AI     │        │  Kokoro-compatible│
│ stt.py           │        │  model string    │        │  HTTP server     │
│  engine+backend  │        │                  │        │                  │
└──────────────────┘        └──────────────────┘        └──────────────────┘
```

## Four separate ideas

Keeping these apart is what makes models swappable:

| Idea | Meaning | In Saylo today |
|---|---|---|
| **Model file** | Weights on disk | `parakeet-unified-en-0.6b-Q8_0.gguf` |
| **Engine (runtime)** | Software that loads and runs a model file | `transcribe-cpp` |
| **Compute backend** | Hardware the engine runs on | `cpu` (default), or `auto`/`vulkan`/`metal`/`cuda`/`rocm` |
| **Catalogue entry** | Saylo's tested recipe for downloading one model | `src/voice_agent/model_catalog.toml` |

A model file is not a program. The same file can be run by any engine that understands its format, on any backend that engine supports.

## Speech-to-text

**Choosing the model** (`models.resolve_stt_model`): the `--model` flag, else `SAYLO_STT_MODEL`, else the catalogue's `default_stt`. The value is either:

- a **catalogue ID**. Saylo looks for the pinned file in the shared Hugging Face cache without any network call. If it is missing, Saylo tells the user to run `voice-agent models download <id>`. It never downloads silently.
- a **file path**. The file is used in place, never copied.

**Running it** (`stt.transcribe_pcm`): the resolved `SttModel(path, runtime)` goes to the engine named by `runtime`. The backend comes from `--backend`, else `SAYLO_STT_BACKEND`, else `cpu`.

**Why one engine goes a long way:** `transcribe-cpp` reads the model family from the GGUF file and supports Parakeet, Whisper, Moonshine, Canary, Voxtral, SenseVoice, and more. Handy uses the same approach.

### Adding Whisper (or another transcribe-cpp model) later

No code change is needed:

1. Download the GGUF (for example from `handy-computer/whisper-base.en-gguf`) and test it: `voice-agent transcribe sample.wav --model /path/to/whisper-base.en-Q8_0.gguf`.
2. If it works, add an entry to `model_catalog.toml`, copying `revision` and `sha256` from the model's Hugging Face page:
   ```toml
   [stt."whisper-base.en"]
   name = "Whisper base.en (Q8_0)"
   runtime = "transcribe-cpp"
   languages = ["en"]
   repo_id = "handy-computer/whisper-base.en-gguf"
   filename = "whisper-base.en-Q8_0.gguf"
   revision = "<40-character commit>"
   sha256 = "<64-character hash>"
   size_mib = 81
   license = "Apache-2.0"
   license_url = "https://…"
   ```
3. Users can then run `voice-agent models download whisper-base.en` and set `SAYLO_STT_MODEL=whisper-base.en`.

`tests/test_models.py` checks that every entry is complete and pinned.

### Adding a different engine later

For a model that `transcribe-cpp` cannot load, such as a future non-GGUF engine:

1. Add a transcription function for that engine with the same contract: mono 16 kHz float32 PCM in, text out.
2. Dispatch to it in `stt.transcribe_pcm` on `model.runtime`.
3. Add catalogue entries with the new `runtime` value.

The CLI, settings, and download flow stay the same. Until a second engine really exists, there is deliberately no plugin system (see `AGENTS.md`).

## Text-to-speech

`tts.synthesize_wav` POSTs text to a Kokoro-compatible server (`SAYLO_TTS_URL`, default `http://127.0.0.1:8880`) and expects mono 24 kHz 16-bit PCM back. The speech model runs in the server's process, so Saylo needs no TTS model files or ONNX/PyTorch dependencies.

**Adding another TTS engine later** (for example Piper): add a function next to `synthesize_wav` for that engine's API and audio format, and select it with a new setting. Keep the WAV-writing step shared.

## LLM

`llm.stream_reply` gives Pydantic AI one model string (`--llm`, else `SAYLO_LLM_MODEL`, else `echo`). Pydantic AI already supports many providers (`google:`, `openai:`, `anthropic:`, `ollama:`, `groq:`, `openrouter:`, …), so adding a provider is a settings change. Each provider reads its own standard key variable.

## Rules that keep this portable

- CPU must always work. GPU backends are opt-in.
- No machine-specific paths, keys, or weights in the repository. User choices live in `.env` (gitignored).
- The catalogue lists only models tested with Saylo, with pinned revisions and verified hashes.
- Downloads go to the shared Hugging Face cache so models are not duplicated across apps.
- Settings precedence is the same everywhere: CLI flag > environment variable > built-in default.
