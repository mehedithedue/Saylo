# Execution Plan: `voice-agent-harness`

Build a minimal, local, streaming voice-agent / call-center harness for learning:

```text
Mic (16 kHz f32) ─▶ Silero VAD (32 ms frames)
                       │
        ┌──────────────┴──────────────┐
        │ Speech onset while speaking │ End of speech turn
        ▼                             ▼
  [BARGE-IN]                    Parakeet STT (16 kHz -> text)
  1. Clear speaker queue              │
  2. Close Kokoro HTTP stream         ▼
     (triggers server job.cancel)   LLM stream (echo / API / codex CLI)
  3. Abort LLM stream                 │ (tokens -> sentence chunks)
                                      ▼
                               Kokoro TTS HTTP stream (24 kHz s16le PCM)
                                      │
                                      ▼
                               Speaker OutputStream (bounded queue)
```

---

## Verified Local Assets (No Duplicate Model Downloads Needed)

| Component | Path / URL | Details |
|---|---|---|
| **Kokoro TTS API** | `http://127.0.0.1:8880` | `read-me-kokoro` (`./kokoro-reader start --engine lite`), `fp32` CPU, 24 kHz s16le mono PCM streaming, cancels synthesis on HTTP disconnect |
| **Parakeet STT GGUF** | `/home/sisir/.cache/huggingface/hub/models--handy-computer--parakeet-unified-en-0.6b-gguf/snapshots/7e948f21b7bdbac698d3318db9d350f1096f3b6c/parakeet-unified-en-0.6b-Q8_0.gguf` | 698 MiB GGUF model already cached by Handy |
| **Silero VAD GGUF** | `/usr/lib/Handy/resources/models/silero-vad-v6.2-F32.gguf` | 1.2 MB GGUF model bundled with Handy |
| **transcribe.cpp native lib** | `/usr/lib/Handy/libtranscribe.so.0.6` | Upstream `transcribe.cpp` `v0.6.0` (CPU + Vulkan GGML backends; exports `transcribe_parakeet_stream_ext_init` + `transcribe_vad_stream_feed`) |
| **Hardware** | i7-1165G7 (8 threads), NVIDIA T500 (4 GB VRAM, compute 7.5), 31 GB RAM | Keep `TRANSCRIBE_BACKEND=cpu` or `auto` (Vulkan) and Kokoro on `lite` CPU so VRAM stays free |

---

## Step 0 — Preflight & Environment Check

**Goal:** Confirm the harness skeleton runs and all external local assets are reachable before installing packages.

1. Run `uv run pytest` in this repo (`tests/test_smoke.py` must pass).
2. Verify the Kokoro server responds:
   - `curl -fsS http://127.0.0.1:8880/health`
   - If down, start it from `../read-me-kokoro`: `./kokoro-reader start --engine lite`
3. Verify both Handy model paths and `/usr/lib/Handy/libtranscribe.so.0.6` exist on disk.
4. Check PipeWire/ALSA audio devices exist (`pactl info`, `arecord -l`, `aplay -l`).

**Done criteria:** `uv run pytest` passes; `/health` returns `healthy`; model paths verified.

---

## Step 1 — Install Core Deps & Verify `transcribe-cpp` (STT + Silero VAD)

**Goal:** Prove Python can load Handy's existing Parakeet GGUF and Silero VAD GGUF via `transcribe-cpp` with zero PyTorch and zero extra model downloads.

1. Add core dependencies via `uv`:
   ```bash
   uv add numpy sounddevice httpx "transcribe-cpp==0.6.0"
   ```
   *(If `transcribe-cpp==0.6.0` is not available or fails to resolve on PyPI, inspect available versions of `transcribe-cpp` or clone `https://github.com/handy-computer/transcribe.cpp` tag `v0.6.0` `bindings/python`.)*
2. Test pointing `transcribe-cpp` at Handy's already-installed library first:
   ```bash
   TRANSCRIBE_LIBRARY=/usr/lib/Handy/libtranscribe.so.0.6 uv run python -c "..."
   ```
   - Inspect what `transcribe_cpp` exposes in Python (`Model`, `VadSession` / streaming APIs, etc.).
   - Load `parakeet-unified-en-0.6b-Q8_0.gguf` and run a quick inference on 1 s of silence + a short mic or synthetic audio test (`16 kHz float32`).
   - Load `silero-vad-v6.2-F32.gguf` (via `transcribe_cpp` if wrapped in Python, or via a small verified `ctypes` wrapper around `transcribe_vad_session_init` / `transcribe_vad_stream_feed` in `/usr/lib/Handy/libtranscribe.so.0.6`).
   - Compare `TRANSCRIBE_BACKEND=cpu` vs `TRANSCRIBE_BACKEND=auto` (Vulkan) latency and pick the faster/more stable default.
3. **Fallback plan (only if `transcribe-cpp` Python bindings are broken or missing VAD/streaming):**
   - Swap STT behind `src/voice_agent/stt.py` to `sherpa-onnx` (streaming Parakeet + Silero VAD in ONNX, CPU, no PyTorch) or `onnx-asr`. Keep the interface identical so later steps do not change.
4. Add `src/voice_agent/config.py` with env-overridable paths (`KOKORO_URL`, `PARAKEET_MODEL`, `VAD_MODEL`, `TRANSCRIBE_LIBRARY`, `TRANSCRIBE_BACKEND`).

**Done criteria:** A CLI check (`uv run python -m voice_agent.cli doctor`) prints Kokoro health, audio input/output devices, Parakeet load time, and Silero VAD test output; unit tests pass.

---

## Step 2 — Streaming Kokoro TTS Client & Cancellable Speaker Playback

**Goal:** Stream 24 kHz raw PCM from `read-me-kokoro` into the speakers with sub-50 ms cancellation.

1. Implement `src/voice_agent/tts.py`:
   - `KokoroTTSClient(base_url="http://127.0.0.1:8880", voice="af_heart", speed=1.0)`
   - `stream_pcm(text: str, cancel_event: threading.Event) -> Iterator[bytes]`:
     - Uses `httpx.Client.stream("POST", "/v1/audio/speech", json={"model": "kokoro", "input": text, "voice": ..., "speed": ..., "response_format": "pcm", "stream": True})`.
     - Iterates raw byte chunks (`iter_bytes(chunk_size=4800)` = 100 ms of 24 kHz s16le mono).
     - Buffers odd trailing byte so downstream always receives whole 2-byte `int16` samples.
     - Checks `cancel_event.is_set()` on every iteration and closes the HTTP response immediately so `kokoro_reader`'s server sets `job.cancel` and stops synthesizing.
2. Implement `src/voice_agent/audio_out.py`:
   - `SpeakerStream(sample_rate=24000, blocksize=1200)` wrapping `sounddevice.OutputStream(dtype="int16", channels=1)`.
   - Bounded thread-safe `queue.Queue(maxsize=25)` (~2.5 s lookahead backpressure).
   - `stop_now()`: sets an internal drop flag, drains the queue immediately, and resets/aborts the playback ring buffer cleanly so speech cuts off within one callback (~25–50 ms).
   - Never writes audio to disk.
3. Add unit tests (`tests/test_tts.py`, `tests/test_audio_out.py`):
   - Mock `httpx` streaming transport; verify odd-byte framing safety and immediate HTTP close when `cancel_event` fires.
   - Verify `SpeakerStream` queue drain & `stop_now()` behavior without requiring physical audio hardware in pytest.
4. Live smoke check: `uv run voice-agent say "Hello, streaming audio works."`

**Done criteria:** `uv run pytest` passes; `voice-agent say` speaks clearly and `Ctrl+C` cuts playback immediately.

---

## Step 3 — Live Mic Capture, Silero VAD Turn Detector, and Parakeet STT

**Goal:** Listen continuously on the mic, detect speech start/end accurately without clipping the first word, and transcribe utterances.

1. Implement `src/voice_agent/audio_in.py`:
   - `MicStream(sample_rate=16000, frame_samples=512)` (32 ms frames matching Silero VAD 16 kHz window) using `sounddevice.InputStream(dtype="float32", channels=1)`.
   - Pushes frames into a thread-safe queue (drops oldest on overrun instead of blocking the audio callback).
2. Implement `src/voice_agent/vad.py`:
   - `SileroVadDetector` wrapping `silero-vad-v6.2-F32.gguf`.
   - `TurnDetector` state machine (pure Python logic, unit-tested independently of the model!):
     - **Pre-roll ring buffer** (`~250 ms` / 8 frames) kept continuously while idle so the first consonant of a turn is never lost.
     - Hysteresis thresholds:
       - `speech_start`: `prob >= 0.50` for `min_speech_frames` (e.g. 3 frames / ~96 ms for turn start, configurable `barge_in_frames` e.g. 8 frames / ~256 ms during TTS playback to reject brief clicks/echo).
       - `speech_end`: `prob < 0.35` continuously for `min_silence_ms` (default `500 ms`).
     - Emits events: `SpeechStarted(barge_in: bool)` and `UtteranceReady(pcm_f32: np.ndarray)`.
3. Implement `src/voice_agent/stt.py`:
   - `ParakeetSTT`: loads `parakeet-unified-en-0.6b-Q8_0.gguf`.
   - `transcribe(pcm_16k: np.ndarray) -> str` (returns cleaned transcript + inference time).
   - Optional: if `transcribe-cpp`'s `stream()` gives clean incremental partials for Parakeet, expose `transcribe_stream()` behind a flag (`--streaming-stt`) while keeping turn-based Parakeet as the rock-solid default.
4. Add unit tests (`tests/test_vad.py`):
   - Feed synthetic probability sequences into `TurnDetector` and verify pre-roll inclusion, short-noise rejection, silence hang-time, and barge-in onset events.
5. Live smoke check: `uv run voice-agent listen` (speak sentences -> prints VAD events, transcript, and STT latency).

**Done criteria:** `uv run pytest` passes; `voice-agent listen` accurately segments and transcribes spoken sentences in real time.

---

## Step 4 — Pluggable LLM Streaming & Sentence Chunker

**Goal:** Stream LLM responses token-by-token and emit speakable sentences immediately so Kokoro starts talking before the full LLM reply finishes.

1. Implement `src/voice_agent/chunker.py`:
   - `SentenceChunker(min_chars=24, max_chars=220)`:
     - Feeds streamed text deltas; flushes on `. ! ?` followed by whitespace or on `\n`.
     - Strips/cleans markdown artifacts (`**`, `` ` ``, bullet prefixes, fenced code blocks) so TTS sounds natural.
     - Unit-tested (`tests/test_chunker.py`) for abbreviations (`Dr.`, `v1.0`), short fragments, long run-on sentences, and final `flush()`.
2. Implement `src/voice_agent/llm.py`:
   - Common interface: `stream_reply(messages: list[dict], cancel_event: threading.Event) -> Iterator[str]`.
   - Voice-first system prompt (concise 1–3 sentence spoken answers, plain words, no markdown tables/code blocks).
   - Backends selectable via `--llm`:
     1. **`echo`** *(default for zero-dependency testing)*: streams a multi-sentence simulated reply token-by-token (lets us test full streaming + barge-in offline without API keys!).
     2. **`openai`** (OpenAI-compatible `POST /v1/chat/completions` with `stream=true` via `httpx` — works with OpenAI, OpenRouter, or local Ollama/llama.cpp via `LLM_BASE_URL` + `LLM_API_KEY` + `LLM_MODEL`).
     3. **`anthropic`** (Anthropic Messages SSE streaming via `httpx` using `ANTHROPIC_API_KEY`).
     4. **`codex`** (runs `codex exec` subprocess as an optional CLI adapter, killing the process group immediately if `cancel_event` is set).
3. Add unit tests (`tests/test_llm.py`, `tests/test_chunker.py`):
   - Mock SSE responses for OpenAI/Anthropic formats and verify clean cancellation mid-stream.

**Done criteria:** `uv run pytest` passes; `echo` and configured API/CLI backend stream sentence chunks cleanly.

---

## Step 5 — Full-Duplex Agent Loop & Barge-In

**Goal:** Wire `Mic -> VAD -> STT -> LLM -> Chunker -> Kokoro TTS -> Speaker` with live barge-in and per-turn latency metrics.

1. Implement `src/voice_agent/agent.py` with an explicit state machine:
   - States: `LISTENING`, `THINKING`, `SPEAKING`.
   - Worker threads / tasks:
     - **Audio Input + VAD loop** (always running — never paused during TTS!).
     - **Turn worker** (`STT -> LLM stream -> SentenceChunker -> TTS request queue`) that checks `turn_cancel: threading.Event` at every step.
     - **TTS + Speaker worker** that streams each queued sentence to Kokoro and feeds `SpeakerStream`.
   - **Barge-in sequence** when `SpeechStarted` fires during `THINKING` or `SPEAKING`:
     1. Set `turn_cancel.set()` (aborts LLM stream + skips remaining queued sentences).
     2. Call `speaker.stop_now()` (clears playback buffer immediately).
     3. Close active Kokoro HTTP stream (triggers `job.cancel` on `read-me-kokoro`).
     4. Wait briefly for the cancelled turn thread to join, record partial assistant text with `"[interrupted]"` in conversation history, and transition cleanly to `LISTENING` with the new utterance's pre-roll audio intact!
2. **Acoustic Echo Mitigation (important on laptops without hardware AEC):**
   - Recommend headphones in terminal startup banner for full-duplex barge-in.
   - Add `--barge-in-threshold` (default `0.65`, higher than idle VAD `0.50`) and `--barge-in-ms` (default `250`) so speaker playback doesn't falsely trigger barge-in when testing without headphones, plus `--no-barge-in` (half-duplex mode) and `--ptt` (push-to-talk via Enter/Space) for noisy environments.
   - Document PipeWire `module-echo-cancel` setup in `README.md` for speaker-based testing.
3. Log structured per-turn latency breakdown:
   - `STT: X ms | LLM first token: Y ms | TTS first audio: Z ms | Total mouth-to-ear: (X+Y+Z) ms`
4. Implement `src/voice_agent/cli.py` subcommands:
   - `voice-agent doctor`
   - `voice-agent say "..."`
   - `voice-agent listen`
   - `voice-agent run --llm echo|openai|anthropic|codex --voice af_heart`
5. Add integration tests (`tests/test_agent.py`):
   - Fake Mic/VAD, fake STT, fake LLM, fake Kokoro stream -> verify normal multi-sentence turn AND mid-speech barge-in cancellation (confirming speaker stop, TTS cancel, and history annotation).

**Done criteria:** `uv run pytest` passes; `uv run voice-agent run --llm echo` demonstrates full conversation + mid-sentence barge-in with real mic and speakers.

---

## Step 6 — Latency Benchmark & Documentation Polish

**Goal:** Measure end-to-end latency on this machine and document findings.

1. Add a `--benchmark` or `scripts/bench_turn.py` helper (using pre-recorded/synthetic speech buffer in memory, never writing audio to disk) to measure:
   - VAD frame time
   - Parakeet Q8_0 STT time (CPU vs Vulkan)
   - Kokoro TTS time-to-first-audio (TTFA)
   - Total mouth-to-ear latency
2. Update `README.md` with measured numbers, CLI flags, PipeWire echo-cancellation tip, and troubleshooting.
3. Update `docs/learning-notes.md` with key takeaways (ring-buffer pre-roll, barge-in race conditions, backpressure, echo vs headphones).

**Done criteria:** All unit + integration tests pass, latency numbers recorded in `README.md`, repo clean.
