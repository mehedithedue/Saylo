# Reviewer guide

A guide to reviewing Saylo milestone by milestone. It covers what each module does, what to check, how to verify, and known limits. The learning docs in `docs/learning/` explain the concepts. This file is the reviewer's checklist.

## Project map

```text
src/voice_agent/
├── cli.py         argparse entry point: transcribe | listen | speak | ask | models
├── models.py      STT model resolution (catalogue ID or path), HF-cache download + SHA-256
├── model_catalog.toml  tested STT models, pinned revision + hash
├── stt.py         WAV → mono 16 kHz float32 → transcribe-cpp on cpu|auto|gpu   [M1]
├── microphone.py  FFmpeg/PulseAudio → in-memory mono 16 kHz float32          [M1]
├── tts.py         text → Kokoro HTTP (/v1/audio/speech) → 24 kHz s16 WAV     [M2]
└── llm.py         text → Pydantic AI Agent (google:/openai:/ollama:/echo) → streamed text  [M3]
tests/             test_stt (audio prep), test_llm (fake models), test_cli (commands, errors, Ctrl+C); no models, network or keys
```

Dependencies: `numpy`, `scipy`, `soundfile`, `transcribe-cpp==0.6.0`, `pydantic-ai-slim[google,openai]`, `huggingface-hub`. Kokoro HTTP uses the standard library. No PyTorch.

## Project-wide invariants (check on every PR)

- No machine-specific paths (`/home/...`) or secrets in committed files. `.env` is gitignored, and `.env.example` holds no secrets.
- No audio or model weights committed (`*.wav`, `*.gguf`, `*.onnx` are ignored, and scratch files go in `tmp/`).
- Each external call turns failures into a one-line `RuntimeError`/`ValueError`, which `cli.py` prints as `voice-agent: …` with exit code 1.
- Unit tests must not need a model, a microphone, a GPU, the internet, or an API key. Real-model checks are labeled separately in the learning docs.
- Product name Saylo. The package stays `voice_agent` and the command stays `voice-agent`.
- Runs on any computer: CPU must keep working without a GPU, and GPU backends stay opt-in.
- No hard-coded model, path, server, or provider. Choices come from `SAYLO_*` settings (flag > env > default).
- No silent downloads. The catalogue holds only tested models with pinned revision + SHA-256.
- Third-party agent skills are not committed: `skills-lock.json` pins them. Only `saylo-*` skills are tracked.

## Milestone 3 — LLM integration

**Files:** `src/voice_agent/llm.py`, `cli.py` (`ask` command), `tests/test_llm.py`, `.env.example`, `.gitignore` (`!.env.example`), `pyproject.toml`/`uv.lock` (`pydantic-ai-slim[google,openai]`).

**Design decisions to evaluate**

| Decision | Why | Trade-off |
|---|---|---|
| Use **Pydantic AI** instead of a hand-written client | Maintained by the Pydantic team, v2 stable. One API over Gemini (native), OpenAI, Anthropic, Ollama, Groq, OpenRouter… Brings tool calling, MCP, structured output, and approvals for later milestones. | +49 transitive packages (incl. `google-genai`, `openai`, `httpx`). No PyTorch. |
| Rejected: LiteLLM | Most popular, but its PyPI releases were compromised twice in 2026 (1.82.7/1.82.8 in March, 1.107.0 in October) | — |
| Rejected: Vercel AI SDK for Python | Public beta, routes through the paid AI Gateway by default, Gemini/Ollama direct use undocumented | Revisit when stable |
| Rejected: any-llm (Mozilla) | Good thin option, but no agent/tool loop, which we'd then hand-write for PLAN §6 | — |
| Model chosen by one string (`SAYLO_LLM_MODEL`, `--llm`) | Switching provider is configuration, not code | Provider-specific options need code later |
| Provider-standard key variables (`GOOGLE_API_KEY`, …) | No custom key plumbing. Pydantic AI never reuses `OPENAI_API_KEY` for another service. | — |
| `PYDANTIC_AI_NO_BANNER` / `PYDANTIC_AI_NO_VERSION_CHECK` default to `1` | Local-first: no banner, no daily network call | Users must opt in to update notices |
| `stream_text(delta=True, debounce_by=None)` | Lowest-latency pieces for M4's sentence splitter | More, smaller pieces |
| Echo model = Pydantic AI `FunctionModel` | Offline tests run the real Agent path | — |

**What to check in the code**

- The env defaults are set *before* the first `pydantic_ai` import (hence the `# noqa: E402`).
- `stream_reply` rejects blank input and wraps `RunTimedOut` in a clear message. Other Pydantic AI errors are already `RuntimeError`s, which `cli.py` catches.
- Tests set `models.ALLOW_MODEL_REQUESTS = False`, so no test can reach a real provider.
- `--llm` (not `--model`) because `--model` is the Parakeet path on `transcribe`/`listen`.
- `cli.py` turns Ctrl+C into `voice-agent: cancelled` with exit code 130 for every command (covered by `tests/test_cli.py`).

**Verify**

```bash
uv run --locked python -m pytest                       # 22 passed, offline (14 when M3 was verified)
uv run --locked voice-agent ask "hello"                # echo: "You said: hello"
uv run --env-file .env --locked voice-agent ask "In one sentence, what is speech-to-text?"
```

**Verified on 2026-12-18:** `google:gemini-4-hydrogen` (free tier), Pydantic AI 2.82.0. Correct one-sentence answer, 12.1 s wall time (0.6 s of that is startup). A streaming run gave its first piece at 2.71 s and finished at 2.84 s. Latency varies a lot between calls.

**Known limits**

- No conversation history yet (Milestone 6).
- No retry or backoff configuration. Pydantic AI supports `retries`; tune later.
- No cancellation yet (barge-in, Milestone 6). `run_stream_sync` accepts a `cancellation_token`.

## Foundation — configurable models and any-hardware support

**Files:** `src/voice_agent/models.py`, `model_catalog.toml`, `stt.py` (`stt_backend`, engine dispatch, backend error), `tts.py` (`tts_settings`), `cli.py` (`models list|download`, `--backend`, optional `--model`), `tests/test_models.py`, `.env.example`, `AGENTS.md`, `.gitignore`, `.agents/skills/saylo-*`, `.claude/skills/saylo-*` (symlinks), `.cursor/`, docs.

**Design decisions to evaluate**

| Decision | Why | Trade-off |
|---|---|---|
| `SAYLO_STT_MODEL` takes a catalogue ID **or** a path | Beginners get a named default, experts bring any file | A path skips the catalogue's hash check |
| Catalogue as TOML data in the package | Adding a tested model is a data change. `tomllib` is in the standard library. | Needs quoting for IDs with dots (tested) |
| Downloads via `huggingface_hub` into the shared cache, pinned revision, SHA-256 verified | Reuses files other apps (e.g. Handy) already downloaded. Reproducible. | Network only on explicit `models download` |
| One engine (`transcribe-cpp`) + a `runtime` field | The engine already loads Parakeet, Whisper, Moonshine… from GGUF metadata (`arch` verified). The field leaves room for another engine without a plugin system. | Only one runtime implemented |
| Backend default `cpu`, opt-in `auto`/named GPU | Works on every machine. `auto` verified to fall back to CPU with no GPU visible. | GPU users must opt in |
| Only Parakeet in the catalogue | Catalogue = tested models only (user asked for Whisper-ready structure, not Whisper) | Others work by path, untested |
| `AGENTS.md` only, no `CLAUDE.md` | Claude Code ≥ 2.1.277 reads `AGENTS.md` natively when no `CLAUDE.md` exists | Older Claude Code needs a `CLAUDE.md` with `@AGENTS.md` |
| Project skills in `.agents/skills/saylo-*`, symlinked into `.claude/skills/` | One copy for every agent. Claude Code only loads `.claude/skills/`. Same layout the skills CLI uses. | Symlinks need `core.symlinks` on Windows checkouts |
| Third-party skills gitignored, pinned in `skills-lock.json` | Dependencies, not source. `npx skills install` restores them (verified dry run). | Contributors need Node 22.2+ to restore them |
| Machine notes moved to `docs/learning/machine-notes.local.md` (`*.local.md` ignored) | Open-source repo must not describe one person's machine | — |

**What to check in the code**

- `resolve_stt_model` never touches the network (`try_to_load_from_cache`). A missing catalogue model raises with the exact download command.
- `download()` re-hashes the file and rejects a mismatch.
- `models download` shows size, source, and license, and refuses without a TTY unless `--yes` is given.
- A named-but-missing backend becomes a readable error (`BackendError` → advice).
- Skill `name:` fields match their folder names (`saylo-*`), as the Agent Skills format requires.

**Verify**

```bash
uv run --locked python -m pytest                                  # 22 passed, offline
uv run --locked voice-agent models list
uv run --locked voice-agent transcribe some.wav                   # default model, CPU
SAYLO_STT_BACKEND=auto uv run --locked voice-agent transcribe some.wav
uv run --env-file .env.example --locked voice-agent ask hello     # example settings work as-is
```

**Verified on 2026-12-18 (Linux x86_64):** default model and explicit path both transcribe "The kitchen light is on."; `auto` used Vulkan; with the Vulkan driver hidden, `auto` fell back to CPU and a named `vulkan` gave the readable error; the wheel contains `model_catalog.toml`; the existing cached Parakeet file matched the catalogue SHA-256.

**Known limits**

- Windows and macOS are not yet tested. `listen` is Linux-only (PulseAudio input).
- Only one catalogue model. Smaller or other-language models work by path but are untested.
- A fresh `models download` (cache empty) was exercised with a mocked Hub call, not a real 697 MiB download in this session. The real file was downloaded earlier with the same pinned revision.
