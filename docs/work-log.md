# Work log

An engineering log of each working session: the starting state, the decisions, what changed, how it was verified, and what is left. The newest entries come first. Concepts are explained in `docs/learning/`, and review checklists are in `docs/reviewer-guide.md`.

---

## 2026-12-18 — Milestone 4 planned: complete voice loop (no code yet)

### Starting state

| Check | Result |
|---|---|
| `pytest` | 22 passed |
| Default Parakeet model | Downloaded |
| Kokoro server on `127.0.0.1:8880` | Not responding. It must be running for the real end-to-end test. |
| Playback tools on the development machine | `ffplay` present, PortAudio library absent |

### Proposed, awaiting approval

`voice-agent talk` runs one turn by joining the existing functions:

```text
record_pcm → transcribe_pcm → stream_reply → synthesize_wav → play_wav
```

| Question | Proposal | Reason |
|---|---|---|
| How to play audio? | `ffplay` | Usually ships with FFmpeg, which the microphone already needs. `sounddevice` needs the PortAudio library, and `PLAN.md` plans browser audio for the main app. |
| When does speech start? | After the full reply | Smallest working loop. Print the time per stage so the delay is visible. Sentence-by-sentence speech waits for Milestone 6. |
| Nothing recognized? | Stop before calling the LLM | There is nothing to answer. |
| TTS unavailable? | Show the written reply, then the error | The answer is not lost. |

Files expected to change: `playback.py` (new), `cli.py`, `tests/test_cli.py`. No new Python dependencies. History, VAD, barge-in, and a UI are out of scope.

---

## 2026-12-18 — Documentation check against code and real runs

### Method

- Git order: every doc was last changed after the code it describes (nothing stale by history).
- Every code line quoted in the learning and architecture docs was compared with the source. Differences were only simplifications (type hints removed, wrapped strings). These are now labelled "simplified".
- Every default in the README, AGENTS.md, setup.md, and .env.example was compared with the code's real defaults. All match.
- Documented commands were re-run for real.

### Verified by running

| Claim | Result |
|---|---|
| M1 writeup example (Flite WAV → transcribe, exact command) | `Turn on the kitchen light`, also with no `--model` |
| setup.md sample output of `models download` | Identical, reproduced with an empty cache in an emulated terminal, answered "n", nothing downloaded |
| Fresh machine without the model | `Model '…' is not downloaded yet (697 MiB). Run: voice-agent models download …` |
| `SAYLO_TTS_URL` / `SAYLO_TTS_VOICE` (new, previously unexercised) | Kokoro spoke with `bf_emma` from settings alone. 54 voices at `/v1/audio/voices`. |
| TTS troubleshooting rows | Wrong voice → `HTTP 400`. No server → `Could not reach Kokoro at …` |
| Pydantic AI prefixes listed in the LLM writeup | All 7 present in the installed library |
| Default Hugging Face cache location | `~/.cache/huggingface/hub`, moved by `HF_HOME`/`HF_HUB_CACHE` (read from the library) |

### Corrected

- `01-speech-to-text.md` said `transcribe_pcm` uses `backend="cpu"`. It now explains the backend is a setting that defaults to CPU.
- `cpu_accel` removed from user-facing tables. The engine accepts it, but its meaning isn't documented upstream, so it isn't recommended.
- Test counts updated (22 now, with the count at the time kept). Windows cache path stated precisely. Architecture diagram box fixed.
- Added an observed limitation: Parakeet transcribed "Saylo" as "Salo". Rare names can be misheard.
- Added `docs/learning/README.md` with the reading order.

---

## 2026-12-18 — Configurable models, any-hardware support, agent setup

### Why

Feedback: Saylo will be open source and must run on any laptop or desktop, including old ones without a GPU. Models must be user-selectable (like Handy, which runs Whisper and Parakeet), with a sensible default that a beginner can install in one step. The structure should be ready to move to Whisper later, without installing it now. Agent files should follow current best practice.

### Research

- `transcribe-cpp` (the engine already in use) supports ~20 STT families, including Whisper, Moonshine, and Parakeet, and reads the family from GGUF metadata (verified: `Model.arch == "parakeet"`). Backends: `auto, cpu, cpu_accel, vulkan, metal, cuda, rocm`.
- Hugging Face org `handy-computer` hosts pinned GGUFs (Whisper tiny→large-v3-turbo, Parakeet variants, Moonshine). Revisions, sizes, SHA-256, and licenses were read from the Hub API.
- Handy: Whisper and Parakeet models, GPU "when available", reuses GGUFs in the Hugging Face cache, supports custom model files.
- Claude Code docs: reads `AGENTS.md` natively (≥ 2.1.277) when there is no `CLAUDE.md`. Loads project skills only from `.claude/skills/`. No official rule on vendoring third-party skill packs. Community practice and the skills CLI support committing `skills-lock.json` and restoring with `npx skills install`.

### What changed

| Area | Change |
|---|---|
| STT model choice | `models.py` + `model_catalog.toml`: `--model`/`SAYLO_STT_MODEL` = catalogue ID or file path; default `parakeet-unified-en-0.6b` |
| Install | `voice-agent models list`, `voice-agent models download [ID] [--yes]` (size/source/license shown, confirmation, SHA-256 check, shared HF cache) |
| Hardware | `--backend`/`SAYLO_STT_BACKEND`, default `cpu`. A missing GPU backend gives advice, not `status 8`. |
| TTS | `SAYLO_TTS_URL`, `SAYLO_TTS_VOICE` (flags still win) |
| Dependency | `huggingface-hub` (already transitive, now explicit) |
| Tests | `tests/test_models.py` (catalogue pinned, resolution, no silent download, hash check, confirmation, backend validation). 22 pass. |
| Agents | `AGENTS.md` rewritten (principles, settings, single source). Saylo skills moved from `.cursor/skills/` to `.agents/skills/saylo-*` with `.claude/skills/` symlinks. Commands renamed `/saylo-*`. Third-party skills gitignored and pinned in `skills-lock.json`. `.cursor/` keeps only Cursor rules. Removed the reference to a non-existent Codex skill. |
| Docs | New `docs/setup.md`, `docs/architecture.md`, `docs/learning/models-and-hardware.md`. README rewritten for open source. Machine notes moved to a gitignored `*.local.md`. Overview, tracker, reviewer guide, learning notes, and M1/M2 notes updated. |

### Not done, deliberately

- Whisper is **not** installed or catalogued (the user asked for structure only). A test download made during research was deleted untested.
- No TTS engine besides Kokoro-compatible servers, and no plugin system. `docs/architecture.md` describes where those would plug in.

### Problems met

1. The TOML table `[stt.parakeet-unified-en-0.6b]` split at the `.`. Fixed by quoting, and a test now validates the catalogue.
2. A named Vulkan backend with no GPU failed with `backend error (status 8)`. It is now wrapped in a readable message.

---

## 2026-12-18 — Full audit after the Pydantic AI switch

### What was checked

| Check | Result |
|---|---|
| Leftovers of the old client (`LLMConfig`, `SAYLO_LLM_PROVIDER/BASE_URL/API_KEY`, `--provider`, `--base-url`, SSE parser) in code, tests, docs | None in `src/` or `tests/`. Remaining mentions are intentional: `PLAN.md` (architecture reference) and the superseded work-log entry. A stale `.pytest_cache` with old test names was deleted. |
| Existing dependency versions after `uv add` | Unchanged: numpy 2.4.6, scipy 1.17.1, soundfile 0.14.0, transcribe-cpp 0.6.0. `uv lock --check` passes. |
| Pydantic AI Python requirement | `>=3.11`, matches the project's `>=3.11,<3.13`. |
| Bad model string (`--llm nonsense`) | `voice-agent: Unknown model: nonsense`, exit 1 |
| Empty question | `voice-agent: Enter something to ask the LLM.`, exit 1 |
| **Ctrl+C during a reply** | **Bug found:** printed a Python traceback (also true for `listen`/`transcribe`). **Fixed:** `cli.py` prints `voice-agent: cancelled` and exits 130. |
| M2 still works | Kokoro Lite 2.0.0 (temporary server on port 18880, CPU, fp32) → `voice-agent speak "The kitchen light is on."` → 24 kHz mono s16 WAV, 1.95 s |
| M1 still works with the re-downloaded Parakeet | `voice-agent transcribe` on that WAV → `The kitchen light is on.` in 1.3 s on CPU |
| Unit tests | 14 passed (new `tests/test_cli.py`: ask output, one-line errors, Ctrl+C, missing Parakeet model, help lists all commands) |

The microphone path (`listen`) was not re-run because it needs a person speaking. It uses the same `transcribe_pcm` function verified above.

### Other changes in this session

- The GPU is a GTX 1060 6GB according to Vulkan, not the T500 in the old notes. The tracker was corrected.
- Installed the `addyosmani/agent-skills` pack at the user's request (26 skills in `.agents/skills/`, symlinked into `.claude/skills/`, recorded in `skills-lock.json`). The installer needs Node ≥ 22.2, so it ran with nvm's Node 22.23.3. The three bundled scripts were read and are benign. `AGENTS.md` still governs how milestone work is done.

---

## 2026-12-18 — Milestone 3 revised: switch to Pydantic AI

### Why

Review feedback: "don't reinvent the wheel; use a well-maintained SDK like others do." The first version hand-wrote an HTTP client and SSE parser for the OpenAI-compatible protocol. It worked, but it meant owning provider plumbing that maintained libraries already do better.

### Why Pydantic AI

Options researched (sources in the reviewer guide and the learning doc):

| Option | Verdict |
|---|---|
| **Pydantic AI** (`pydantic-ai-slim`) | **Chosen.** Pydantic team, v2 stable since June 2026, frequent releases. Native Gemini plus OpenAI, Anthropic, Ollama, Groq, OpenRouter… Streaming, tool calling, MCP, structured output, and human approval, all of which `PLAN.md` §6 needs later. |
| any-llm (Mozilla) | Runner-up. Stable, thin, built on official SDKs, but no agent/tool loop. |
| Official `openai` SDK + `base_url` | What LiveKit uses for compatible providers. Still a single protocol, no native Gemini. |
| Vercel AI SDK for Python (`ai`) | Public beta. Defaults to routing through the paid Vercel AI Gateway. Excellent in TypeScript, too early in Python. |
| LiteLLM | Most popular, but PyPI releases were compromised twice in 2026 (credential stealer). Saylo holds API keys, so rejected. |

What voice frameworks do: LiveKit Agents and Pipecat both build on maintained provider SDKs and plugins, not hand-rolled HTTP.

### What changed

| File | Change |
|---|---|
| `pyproject.toml`, `uv.lock` | Added `pydantic-ai-slim[google,openai]` (2.82.0). |
| `src/voice_agent/llm.py` | Rewritten: `resolve_model` (flag → `SAYLO_LLM_MODEL` → `echo`), `ECHO_MODEL` (`FunctionModel`), `stream_reply` (Agent + `run_stream_sync` + `stream_text(delta=True, debounce_by=None)`). Removed the HTTP client, SSE parser, and `LLMConfig`. Disables the library banner and version check by default. |
| `src/voice_agent/cli.py` | `ask --llm MODEL` replaces `--provider/--model/--base-url`. |
| `tests/test_llm.py` | Rewritten around `FunctionModel`, 6 tests, `ALLOW_MODEL_REQUESTS = False`. |
| `.env.example`, `.env` | `SAYLO_LLM_MODEL=google:…` + `GOOGLE_API_KEY`. The key was carried over without printing it. |

### Verification

| Check | Result |
|---|---|
| `pytest` | 8 passed, offline |
| echo CLI | `You said: turn on the kitchen light`, 0.63 s |
| Missing key | Pydantic AI's message: "Set the `GOOGLE_API_KEY` environment variable…" |
| Real Gemini stream | First piece 2.71 s, done 2.84 s, 3 pieces |
| Real Gemini CLI | Correct answer, 12.1 s wall time (Gemini latency varies) |
| Secret scan | Key only in `.env` |

### Observations

- The first piece arrived at 2.7 s on the native Gemini API, versus 9.1 s earlier through the OpenAI-compatible endpoint. That is one sample each, so not a benchmark. The 12.1 s CLI run shows large variance either way.
- Pydantic AI prints a promo banner and checks for updates daily unless told not to. Both are now off by default.

---

## 2026-12-18 — Milestone 3: LLM integration (first version, superseded)

> The client described below was replaced the same day by Pydantic AI (entry above). It is kept for the record.

### Starting state

- Milestones 1 (speech-to-text) and 2 (text-to-speech) were complete and committed (`63a394a`). The tests passed (2/2).
- **Environment drift found:**
  - The Parakeet GGUF was missing from the Hugging Face cache.
  - The Kokoro server project had moved on disk.
  - No LLM was reachable: no local server and no API key.

### Decisions

| Question | Decision | Reason |
|---|---|---|
| Which LLM protocol? | One **OpenAI-compatible** `/chat/completions` client (user's choice) | One small client covers Gemini, OpenAI, Groq, OpenRouter, Ollama, and LM Studio. No SDK dependency. |
| Which real model to verify with? | **Gemini** `gemini-4-hydrogen` on the free tier, via `https://generativelanguage.googleapis.com/v1beta/openai` | User's key. Gemini serves the OpenAI wire format, so no Gemini-specific code was needed. |
| Streaming or one-shot replies? | **Streaming** (`stream: true`, server-sent events) | Milestone 4 can start speaking the first sentence before the answer is finished. |
| Where do settings and keys live? | `SAYLO_LLM_*` environment variables, loaded from a gitignored `.env` with `uv run --env-file .env` | Keys stay out of code, Git, and shell history. `.env.example` documents the variables. |
| How to test without spending quota? | An `echo` provider, plus a real local HTTP server in the tests that streams fake SSE | Tests are offline and deterministic but still exercise real HTTP and parsing. |
| Parakeet missing | Re-downloaded with `hf download` into the shared Hugging Face cache (user approved) | Needed for Milestone 4. It reuses the standard cache, so there is no project-local copy. |

### What changed

| File | Change |
|---|---|
| `src/voice_agent/llm.py` | **New.** `LLMConfig` (env + flag config), `build_messages` (voice system prompt + user message), `stream_reply` (provider switch), `_echo`, `_openai_compatible` (HTTP + error mapping), `parse_sse_text` (SSE → text pieces). Standard library only. |
| `src/voice_agent/cli.py` | New `ask` command with `--provider`, `--model`, `--base-url`. Prints pieces as they stream. |
| `tests/test_llm.py` | **New.** 9 tests: SSE parsing, stream errors, echo, blank input, config precedence, streaming over real local HTTP, HTTP 404, stalled stream, missing model. |
| `.env.example` | **New.** Template for the LLM settings, without secrets. |
| `.gitignore` | `!.env.example`, so the template is tracked while `.env` stays ignored. |
| `docs/learning/03-llm-integration.md` | **New.** Learning writeup with the real Gemini outputs. |
| `docs/learning/00-project-overview.md` | **New.** Project map: pipeline, what runs where, commands, layout. |
| `docs/reviewer-guide.md` | **New.** Per-milestone review checklist, starting with Milestone 3. |
| `docs/work-log.md` | **New.** This file. |
| `docs/learning/progress.md` | Milestone 3 checked, Milestone 4 marked next, machine notes updated. |
| `docs/learning-notes.md` | Five new one-line concepts. |
| `README.md` | Current scope and "Ask the LLM" instructions. |

Not changed: `stt.py`, `tts.py`, `microphone.py`, dependencies (`pyproject.toml` and `uv.lock`), and the Kokoro project.

### Verification

| Check | Result |
|---|---|
| `uv run --locked python -m pytest` | **11 passed** (offline) |
| `voice-agent ask "turn on the kitchen light"` (echo) | `You said: turn on the kitchen light` |
| `voice-agent ask` with no model set | `voice-agent: Set an LLM model with --model or SAYLO_LLM_MODEL.` exit 1 |
| `voice-agent ask` against a closed port | `Could not reach the LLM at …: Connection refused` exit 1 |
| Real Gemini, one sentence | Correct answer, 5.9 s wall time |
| Real Gemini, timed stream | 3 pieces, first at 9.1 s, done at 10.3 s |
| Real Gemini, first timed attempt | Stalled and hit the 60 s read timeout, so the timeout message was reworded and a test added |
| Secret scan (`grep -rF <key>`) | Key found only in the gitignored `.env` |
| Parakeet download | `snapshots/843b1b1…/parakeet-unified-en-0.6b-Q8_0.gguf`, 731,357,568 bytes. Not yet run (Milestone 4). |

### Problems met

1. **Gemini stall.** One streamed request returned headers and then nothing for 60 s. The original code reported "Could not reach the LLM", which was wrong because the server *was* reached. Fix: catch `TimeoutError` separately and say "The LLM sent nothing for 60 seconds; try again". A retry succeeded.
2. **High first-token latency (~9 s).** This is a property of the model or tier, not the code; most of the wait comes before the first piece. Revisit with a faster model when tuning latency in Milestone 6.
3. **Missing `.env` at first.** The file wasn't on disk when the run was first attempted. It was created afterwards with owner-only permissions (`600`).

### Follow-ups

- [ ] Milestone 4: mic → Parakeet → LLM → sentence chunker → Kokoro → speaker.
- [ ] Consider retry/backoff for HTTP 429/5xx (free tier).
- [x] `OPENAI_API_KEY` fallback concern: resolved by the switch (Pydantic AI never reuses it for other services).
- [ ] Conversation history (Milestone 6).
