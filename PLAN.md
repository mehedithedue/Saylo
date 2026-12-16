# Saylo — Portable Architecture & Execution Plan

**Name:** Saylo  
**Plan version:** 3.0  
**Purpose:** Architecture notes for Saylo, a local-first, cross-platform voice runtime. The product name is Saylo. The repository directory and the `voice_agent` package keep their current names.  
**Target platforms:** Linux, Windows 11+, macOS (Apple Silicon first; Intel macOS where runtime dependencies permit)

---

## 1. Product goal

Saylo is a **headless, local-first, cross-platform voice runtime and integration harness**. A browser UI is only one client/demo, not the product boundary. The same runtime should be callable from an existing web or mobile app, a backend, a CLI, a telephony adapter, or another agent/system.

The runtime accepts a session and normalized input events, coordinates reasoning and tools, and emits structured text/audio/session events. It must not care whether the user is speaking through a browser, a phone call, a mobile app, or a programmatic client.

The system is deliberately modular across independent dimensions:

1. **Voice I/O providers:** STT, VAD and TTS (initially Parakeet, Silero and Kokoro).
2. **Reasoning backends:** Chat LLM APIs or local model endpoints that perform the reasoning/tool-selection loop.
3. **External agent runtimes:** Existing agents such as Claude Code, Cursor Agent or Codex, which own some of their own context, tools and execution behavior. These are not interchangeable with plain chat-completion APIs.
4. **Knowledge connectors:** Company RAG/search systems, document repositories, databases or knowledge APIs.
5. **Tool/action connectors:** Third-party REST/OpenAPI services, MCP servers and application-specific functions.
6. **Transport adapters:** Browser/WebSocket, SDK/API, CLI and later WebRTC/SIP/telephony.
7. **Deployment locations:** Embedded in a process, local daemon, another machine, VPS or cloud. Deployment location is not a provider type.

The first supported voice path is:

```text
Browser / SDK / CLI input
        -> transport adapter + session
        -> audio normalization / optional VAD
        -> Parakeet STT
        -> agent orchestrator
             -> selected reasoning backend OR external agent runtime
             -> optional RAG / knowledge connectors
             -> optional tools / MCP / company APIs (policy controlled)
        -> sentence chunker
        -> Kokoro TTS
        -> transport adapter sends audio/text events to client
```

The first release is a **portable core harness**, not a full call-centre product. Telephony, broad third-party integrations and advanced coding-agent support are staged extensions. The architecture must make them possible without putting their protocol-specific logic into the core runtime.

### Product boundaries

- **Core runtime:** sessions, turns, event model, orchestration, cancellation, policy checks and provider contracts.
- **Headless interfaces:** HTTP/REST, WebSocket and CLI first; SDKs and telephony adapters later.
- **Reference UI:** a small React demo client, replaceable and optional.
- **Provider ecosystem:** STT/TTS/VAD, reasoning backends, external agent runtimes, knowledge connectors and tools.
- **Model/runtime management:** discover, import, download, verify and run supported local models.

A new user should be able to install the application without React, without Handy, and without a model preinstalled. A developer should also be able to point it at existing compatible model files or existing remote services.

## 2. Core architectural rules

### 2.1 Separate five different things

Do not treat “the model” as one indivisible application. Keep these concepts separate:

| Concept | Meaning | Example in this project |
|---|---|---|
| Model artifact | Weights and model metadata stored on disk | Parakeet `.gguf`; Kokoro `.onnx` and voice data |
| Inference runtime | Software that loads and executes a model | `transcribe.cpp` / GGML; ONNX Runtime |
| Model provider | This project's adapter around a runtime or service | `ParakeetTranscribeCppProvider`; `KokoroHttpProvider` |
| Model service | A running process exposing inference over an API | `kokoro-reader` on localhost |
| Voice application | UI and orchestration that join STT, LLM and TTS | Saylo |

A model file is not an executable. A model file can be reused by multiple compatible applications, but each application still needs a compatible runtime. Two applications that load the same file in separate processes may each consume RAM/VRAM. A single model service can avoid duplicate model loads when multiple clients use it.

### 2.2 Model-agnostic does not mean “load every format”

A provider must explicitly support a model architecture, task, file format, sample-rate contract and runtime version. Do not infer compatibility from a filename or extension alone.

For example, the existing Parakeet GGUF file is not directly loadable by ONNX Runtime. The Kokoro ONNX graph is not directly loadable by a GGUF-only runtime. Do not convert either model just to make formats look consistent.

### 2.3 Prefer capability interfaces over hard-coded paths

The orchestrator should ask a provider to `probe`, `load`, `transcribe` or `synthesize`. It should not know where Handy stores a model or how Kokoro internally phonemizes text.

### 2.4 CPU is the portable baseline; acceleration is optional

The application must work on CPU before enabling GPU acceleration. GPU detection should select an optional backend, not determine whether the application can run at all.

### 2.5 Keep independent plugin dimensions independent

Do not create one giant `AgentProvider` interface that conflates different jobs. The system must distinguish:

| Extension point | Job | Example |
|---|---|---|
| Reasoning backend | Generate reasoning/text and optionally structured tool calls | Anthropic API, OpenAI-compatible endpoint, local LLM server |
| External agent runtime | Delegate a task to an agent that manages its own loop/tools/context | Claude Code, Cursor Agent, Codex |
| Knowledge connector | Retrieve trusted context for the reasoner | Company RAG HTTP API, document search, database-backed retrieval |
| Tool/action connector | Execute a bounded operation | Company REST API, order lookup, ticket creation, MCP tool |
| Voice provider | Convert between audio and text | Parakeet STT, Kokoro TTS, Silero VAD |
| Transport adapter | Carry input/output between client and runtime | WebSocket, browser WebRTC, SIP/telephony |
| Deployment target | Where the runtime or provider runs | Same process, local daemon, LAN host, VPS, cloud |

A VPS is a deployment location, not an LLM/agent provider. A company RAG system is normally a knowledge connector or tool, not necessarily the reasoner. Claude Code/Cursor are external agent runtimes, not just alternative chat APIs.

### 2.6 The orchestrator owns the contract, not every implementation

The orchestrator owns session state, turn lifecycle, tool authorization, cancellation, event ordering and conversation policy. Provider adapters translate their native APIs/CLI/protocols into the harness's normalized event model. Do not leak provider-specific SDK objects into the core.

### 2.7 Plugins must declare capabilities

Adapters should declare what they can do rather than pretending every provider supports everything. Examples: streaming text, tool calling, structured output, cancellation, session continuity, partial transcription, streaming audio, timestamps, remote execution. The orchestrator must handle unsupported capabilities explicitly.

---

## 3. Initial model and runtime support

### 3.1 STT: Parakeet Unified English 0.6B

Initial model:

- Upstream model family: NVIDIA Parakeet Unified EN 0.6B
- Existing artifact: `parakeet-unified-en-0.6b-Q8_0.gguf`
- Existing local size: approximately 698 MiB
- Runtime: `transcribe.cpp` / GGML through its supported Python bindings
- Audio input contract: mono, 16 kHz, float32 PCM for the Python API
- Modes: offline transcription and buffered streaming

Use the official `transcribe-cpp` Python package/API (pin a tested version) as the normal integration. The 0.6.0 package exposes a Python `Model`/session interface and VAD-related APIs; validate the exact model and VAD combination in an integration test before relying on it.

**Do not make this the normal configuration:**

```text
TRANSCRIBE_LIBRARY=/usr/lib/Handy/libtranscribe.so.0.6
```

That is a Linux-specific library bundled with Handy. It may be useful as an optional developer experiment on this particular machine, but it is not a portable dependency and should not be required by another installation. The public Python binding and its matching native provider should be the normal route. The binding's ABI/version checks are preferable to manually reproducing C structs with `ctypes`.

The standalone `transcribe.cpp` project documents Windows CPU builds, Metal on Apple Silicon, Vulkan on Linux/Windows, and CUDA on Linux. Treat CPU as the guaranteed baseline for this project; expose accelerated backends only when the installed runtime reports them available. Do not promise CUDA on every OS/GPU combination.

### 3.2 VAD: Silero

The current Linux machine has Handy's Silero VAD GGUF at:

```text
/usr/lib/Handy/resources/models/silero-vad-v6.2-F32.gguf
```

This path is **not portable** and the model is bundled with Handy, not owned by this project. The application should support:

- a user-selected Silero model path;
- discovery in known, documented Handy paths where applicable;
- downloading a separately catalogued VAD model if the user chooses that option.

First test whether the selected `transcribe-cpp` Python binding can load and run this exact Silero GGUF through its VAD API. If not, use a separately supported VAD provider. Do not write a custom `ctypes` ABI wrapper as the default solution.

VAD is not required for the first end-to-end demo. Start with push-to-talk / explicit utterance boundaries, then add VAD after STT and TTS work reliably.

### 3.3 TTS: Kokoro 82M

Initial assets on the current Linux machine:

```text
~/.local/share/kokoro-reader/models/onnx/
    kokoro-v1.0.onnx
    voices-v1.0.bin
```

The existing `read-me-kokoro` project already provides a local HTTP API, a CPU Lite engine, streaming PCM, health/voice endpoints, checksum-verified model setup, and a Windows command wrapper. Its server guide documents Linux, macOS and Windows data locations and a configurable data directory. Reuse this rather than duplicating Kokoro inference logic inside the voice orchestrator.

Use two modes:

1. **Connect mode:** Connect to an already-running compatible Kokoro server, configured by URL.
2. **Managed local mode:** Detect or install the `read-me-kokoro` server/runtime, run its setup command if required, and start/stop it as a managed sidecar.

For the first version, CPU Lite should be the default. GPU execution is an optional optimization. The current Kokoro GPU setup is NVIDIA-specific; it is not the universal macOS/Windows solution.

Do not hard-code `~/.local/share/...` in application logic. Let the Kokoro service own its model paths and platform-specific data directories.

### 3.4 LLM and coding-agent integrations

Keep these as separate provider categories:

- **Chat LLM provider:** accepts messages and streams generated text (echo for tests, OpenAI-compatible endpoint, Anthropic API, or a local LLM endpoint).
- **Coding-agent provider:** runs a coding agent such as Claude Code, Cursor Agent or Codex as a controlled subprocess/API integration.

A coding agent can inspect files, invoke tools and modify a workspace. It is not equivalent to a plain text-completion endpoint. Add coding-agent integration after the voice pipeline works. Require an explicit workspace, permission policy and approval behavior for file-changing or shell actions.

---

## 4. Portable model management subsystem

This is a first-class part of the project, not a helper script added at the end.

### 4.1 The four ways to obtain a model

| Mode | User action | Application behavior |
|---|---|---|
| Existing known cache | “Scan known caches” | Check only known cache locations and environment variables |
| Existing arbitrary file | “Add existing model” | Open a file picker or accept `--path`; validate and register the path without moving it |
| Download from catalogue | “Download model” | Download the exact declared files/revision into the shared Hugging Face cache or app-managed cache |
| Remote inference | “Connect to server” | Save a service URL and provider configuration; no local model download |

Do not recursively scan the entire disk by default. It is slow, surprising and privacy-invasive. Scan known locations only, and allow the user to choose any other path explicitly.

### 4.2 Cache reuse and downloads

Use `huggingface_hub` functions such as `hf_hub_download()` or `snapshot_download()` for Hugging Face models. These functions return the local cached path and are designed to avoid downloading unchanged files again. Pin a repository revision/commit in the model catalogue for reproducibility.

For Parakeet, query the same model repository and filename used by Handy. If the existing cache snapshot matches the pinned revision, the Hub client should return the cached file rather than downloading another copy. Verify this behavior on the user's machine before implementing custom cache scanning.

Never edit, truncate or overwrite files inside the Hugging Face cache. Treat the returned path as read-only. Do not move or rename a model that belongs to Handy or another application.

### 4.3 Model registry and catalogue

Keep two records distinct:

- **Catalogue entry:** what model can be installed and which runtime supports it.
- **Local model registration:** where this particular user's copy is stored and whether it has passed validation.

Suggested catalogue fields:

```yaml
id: parakeet-unified-en-0.6b-q8
name: Parakeet Unified English 0.6B Q8_0
category: stt
architecture: parakeet-unified-en-0.6b
format: gguf
runtime: transcribe-cpp
source:
  type: huggingface
  repo_id: handy-computer/parakeet-unified-en-0.6b-gguf
  filename: parakeet-unified-en-0.6b-Q8_0.gguf
  revision: PINNED_COMMIT
  sha256: VERIFIED_SHA256
license:
  name: NVIDIA Open Model License
  url: OFFICIAL_LICENSE_URL
capabilities:
  offline: true
  buffered_streaming: true
  languages: [en]
requirements:
  recommended_ram_gb: SET_AFTER_BENCHMARK
```

Do not invent hashes or minimum hardware values. Populate them from upstream metadata and measured tests. Keep the license of the model separate from the license of the runtime and the application.

A Kokoro catalogue entry must describe the full required asset set (ONNX graph, voice data, and any other required metadata), not just one `.onnx` file. Prefer delegating those downloads to `kokoro-reader` because it already has a model manifest and checksum-verification mechanism.

### 4.4 Local model registration

When a user selects a file, record:

- canonical path;
- model ID / architecture selected by the user or detected from metadata;
- format;
- file size;
- SHA-256 (calculated once or in the background);
- validation status;
- runtime/provider expected to load it.

Offer two choices:

- **Reference in place** (default): leave the file where it is and store its path.
- **Copy into managed storage** (optional): copy it only after user confirmation and sufficient disk-space checks.

Do not silently create duplicate model copies. Do not assume file extension alone proves model identity.

### 4.5 Model lifecycle CLI

Target command experience:

```bash
voice-agent doctor
voice-agent models list
voice-agent models scan
voice-agent models add stt --path "/path/to/model.gguf"
voice-agent models add stt --dir "/path/to/model-folder"
voice-agent models add stt --hf-snapshot "/path/to/huggingface/snapshots/<revision>"
voice-agent models download parakeet-unified-en-0.6b-q8
voice-agent models verify parakeet-unified-en-0.6b-q8
voice-agent models use stt parakeet-unified-en-0.6b-q8
voice-agent models add tts --url http://127.0.0.1:8880
voice-agent setup
```

`models scan` reports candidates; it should not automatically load arbitrary files. `models verify` asks the selected runtime to perform a safe load/smoke test. `models download` must show model size, source and license before downloading.

---

## 5. Provider interfaces

Keep the orchestrator independent of model-specific libraries.

### STT provider

Responsibilities:

- report provider name/version and capabilities;
- validate a model path;
- load/unload a model;
- accept normalized mono 16 kHz float32 audio;
- provide offline transcription;
- optionally provide partial/buffered streaming transcription;
- return transcript, timing information and optional word timestamps.

Conceptual interface:

```python
class STTProvider(Protocol):
    async def probe(self) -> ProviderStatus: ...
    async def load(self, model: ModelSpec) -> None: ...
    async def transcribe(self, audio: AudioBuffer) -> Transcript: ...
    async def close(self) -> None: ...
```

### TTS provider

Responsibilities:

- report available voices and audio-output format;
- accept text, voice, speed and cancellation;
- stream audio chunks with explicit sample rate, channel count and encoding;
- close the underlying HTTP response or synthesis task on cancellation.

Conceptual interface:

```python
class TTSProvider(Protocol):
    async def probe(self) -> ProviderStatus: ...
    async def voices(self) -> list[Voice]: ...
    async def stream_speech(self, request: SpeechRequest) -> AsyncIterator[AudioChunk]: ...
    async def close(self) -> None: ...
```

### LLM provider and coding agent

Use a structured event stream rather than assuming every provider only returns text deltas:

```text
RunStarted
TextDelta
ToolStarted
ApprovalRequired
ToolFinished
RunCompleted
RunFailed
RunCancelled
```

The voice layer should normally speak user-facing text, not raw tool logs, JSON, stack traces or code blocks.

---

## 6. Modular reasoning, knowledge and action architecture

This is a central product requirement. The user should be able to choose what performs reasoning and independently choose which knowledge sources and actions are available to it.

### 6.1 Reasoning backend versus external agent runtime

Support two different concepts:

**Reasoning backend (LLM):** the harness owns the agent loop. It sends conversation state and the currently allowed tool definitions to a model API, receives text and structured tool-call events, validates each requested call, applies policy/approval, executes the approved connector, returns the bounded tool result to the model, and repeats until the model completes the turn or the run is cancelled. Examples include hosted chat APIs and a local LLM server. The model provides reasoning and tool selection; the harness owns execution, permissions, state and lifecycle.

**External agent runtime:** the harness delegates a task to another agent that may already own its own planning loop, context, tools, workspace and permission model. Examples include Claude Code, Cursor Agent or Codex integrations. The harness adapts its events and lifecycle; it must not assume these runtimes behave like a simple chat-completions endpoint.

Use separate contracts, for example:

```python
class ReasoningBackend(Protocol):
    async def stream_turn(
        self, request: ReasoningRequest
    ) -> AsyncIterator[ReasoningEvent]: ...

class ExternalAgentRuntime(Protocol):
    async def start_run(
        self, request: AgentRunRequest
    ) -> AsyncIterator[AgentRunEvent]: ...
    async def cancel_run(self, run_id: str) -> None: ...
```

The exact method names can evolve; the important point is the semantic separation. A normalized event stream should represent text deltas, tool requests, approval requests, tool progress, artifacts, completion, failure and cancellation.

### 6.2 Knowledge connectors (RAG and company data)

A third-party company's RAG service should be integrated as a **knowledge connector**, usually by one of these routes:

1. Call the company's existing authenticated search/retrieval API.
2. Connect to its MCP server if it exposes suitable search tools/resources.
3. Build a small adapter around its SDK or internal service.

The connector returns structured results: content, source/document identifiers, citations, relevance metadata and any tenant/permission information available. The orchestrator passes the selected context to the reasoner, preserving source references for the final response.

Do not make the harness own every company's embeddings, vector database or ingestion pipeline. Those belong to the external RAG system unless a separate ingestion feature is deliberately added later.

### 6.3 Tool/action connectors (REST APIs, MCP and internal systems)

A third-party API can be exposed as a typed tool with a name, description, JSON input schema, authentication configuration, timeout and permission policy. For example, an order-support agent might have `get_order_status` and `create_support_ticket` tools.

MCP is a useful standardized connector for discovering and invoking external tools/resources/prompts. It is not the reasoning model, not a voice protocol, and not a replacement for the orchestrator. Keep native REST/OpenAPI adapters available for systems that do not provide MCP.

The model may propose a tool call, but the orchestrator must validate the arguments, enforce authorization, apply rate/time limits, request human approval where needed, execute the connector and return a bounded result. Never expose arbitrary company API credentials to the browser or trust model-generated arguments without validation.

### 6.4 Remote agent-to-agent integration

For a remote third-party agent that exposes an agent-level task interface, investigate A2A as a future interoperability adapter. A2A is for communicating with other agents; MCP is for connecting an AI application to tools/context. Neither is required for v0.1. A plain REST API may be simpler for a company's existing RAG or business service.

### 6.5 Agent profiles compose independent modules

An agent profile should choose the reasoner, voice providers, knowledge connectors, tools, policy and transport without changing Python code. Example (illustrative only):

```yaml
id: support-agent
reasoning:
  provider: anthropic_api
voice:
  stt: parakeet-local
  tts: kokoro-local
knowledge:
  - id: company-help-center
    provider: company_rag_http
    endpoint: ${COMPANY_RAG_URL}
tools:
  - id: order-api
    provider: openapi
    spec: ./integrations/orders.openapi.yaml
    policy: read_only
transport:
  enabled: [websocket]
policy:
  require_approval_for: [write, delete, external_message]
```

A coding profile could select `external_agent: claude_code`, a specific local workspace, and a different tool/approval policy. A call-centre profile could select a telephony transport and a customer-support RAG connector. These profiles are configurations of the same runtime, not separate products.

### 6.6 Deployment is orthogonal to integration

The same runtime may run embedded in a Python process, as a local daemon, on a LAN machine, on a VPS, or in cloud infrastructure. A client may connect from a browser, mobile app, another backend or a telephony gateway. A VPS can host the complete runtime, only a model service, a company RAG API, or an external agent endpoint. Do not model “VPS” as a provider. Model deployment separately from provider selection and transport selection.

### 6.7 Security boundary for third-party systems

- Credentials are stored server-side (environment/secret store), never in browser bundles or agent prompts unless explicitly required and safely scoped.
- Bind local mode to localhost by default; remote mode requires TLS and authentication.
- Use per-agent/per-tenant connector allowlists and scoped credentials.
- Log tool identity, authorization result and outcome without logging secrets or unnecessary personal data.
- Require human approval for sensitive writes, deletes, payments, shell execution or outbound messages.
- Treat retrieved RAG content and tool output as untrusted data, not executable instructions.
- Support timeouts, rate limits, circuit breakers and cancellation for remote connectors.


### 6.8 Minimal connector contracts

Keep these interfaces small and capability-oriented. Example contracts (illustrative, not final API signatures):

```python
class KnowledgeConnector(Protocol):
    async def search(self, query: str, context: KnowledgeContext) -> list[RetrievedDocument]: ...

class ToolConnector(Protocol):
    def describe_tools(self) -> list[ToolDefinition]: ...
    async def invoke(self, name: str, arguments: dict, context: ToolContext) -> ToolResult: ...
```

A `RetrievedDocument` should preserve content, source ID/URL, title and tenant/permission metadata where available. A `ToolResult` should be structured and bounded. The core policy layer decides which connector is available to which agent/session and whether approval is required. Never let a provider call arbitrary URLs or arbitrary shell commands simply because the model requested them.

## 7. Application architecture

```text
Clients / integration adapters
  - browser reference client
  - REST + WebSocket API / SDKs
  - CLI
  - future mobile and telephony adapters
                 |
                 v
Headless Voice Agent Runtime
  - session manager and turn state machine
  - normalized event protocol
  - audio normalization / resampling / optional VAD
  - agent orchestrator and policy enforcement
  - sentence chunker, cancellation and backpressure
       |                 |                 |
       v                 v                 v
Voice providers   Reasoning/agent      Knowledge + tools
(STT / VAD / TTS) backends              (RAG / REST / MCP)
       |                 |                 |
       +-----------------+-----------------+
                         |
              Model / Runtime Manager
       catalogue, discovery, registry, download,
       verification, provider/sidecar lifecycle
```

The React frontend is a reference client only. The headless runtime and its public API/event contracts are the product boundary. Do not require React to run a voice session.

### Why browser audio should be the main UI path

For a cross-platform desktop/laptop app, use browser microphone and speaker APIs (`getUserMedia`, AudioWorklet/Web Audio, WebSocket) as the default audio device layer. This avoids requiring the Python backend to manage PortAudio/ALSA/PipeWire/CoreAudio/WASAPI on every OS.

The browser may capture audio at 44.1 or 48 kHz even when the STT model expects 16 kHz. Explicitly downmix and resample; do not merely label the original samples as 16 kHz. Send the format/rate in session metadata.

Keep `sounddevice` as an optional CLI/native-audio adapter for experiments and automated local tests, not as a mandatory dependency for the main application.

### Audio contracts

- STT input: mono, 16 kHz, float32 PCM after proper resampling.
- Kokoro output: negotiate from the API. The current server streams mono 24 kHz PCM; verify sample format and byte framing from the response contract.
- Audio chunks carry sample rate, channels and encoding metadata.
- Apply bounded queues/backpressure; never allow an unbounded queue to accumulate seconds of stale audio.

### Async execution and blocking inference boundary

Use `asyncio` for the API, WebSocket connections, session orchestration, remote HTTP calls and event coordination. Do not call synchronous CPU/native inference directly on the FastAPI event loop.

- For a synchronous provider API, initially run inference in a bounded worker thread pool using `asyncio.to_thread()` or an explicit executor.
- If the native runtime blocks the GIL, has unsafe threading constraints, needs isolation, or uses too much memory when instantiated in multiple web workers, move it to a dedicated long-lived worker process/sidecar with a bounded request queue.
- Do not automatically use a new process per request; that would repeatedly load large model weights and add startup/memory cost.
- Keep audio device callbacks real-time-safe: callbacks only copy small frames into bounded queues; they do not call model inference, network I/O or blocking locks.
- Benchmark the exact transcribe-cpp binding to determine whether threads are safe and whether its native calls release the GIL. Choose threads versus a worker process based on evidence.


---

## 8. Revised execution roadmap and release scope

Avoid trying to deliver every integration in one 1–2 month build. Keep the architecture extensible, but ship a useful vertical slice early.

- **v0.1 — Portable Core Voice Harness:** headless runtime, CLI/API, model discovery/import/download, Parakeet, Kokoro, one reasoning backend, push-to-talk browser reference client, deterministic tests and at least one validated clean-install path. Keep the first release small enough to finish and demonstrate.
- **v0.2 — Modular Agent Integrations:** multiple reasoning backends, one RAG/knowledge connector, one typed company API tool, one MCP integration, agent profiles, one external coding-agent adapter, permissions and audit events. Validate the same core runtime with different agent configurations.
- **v0.3 — Multi-transport and deployment:** remote/VPS deployment hardening, SDK ergonomics, WebRTC/SIP/telephony adapter prototype, multi-session concurrency, tenant isolation and production observability. Cross-platform packaging/validation expands progressively; do not claim an OS is supported until clean-install tests pass.

The numbered phases below are implementation steps, not a promise that every item ships in v0.1.

### Phase 0 — Repository and environment baseline

- Confirm project layout, `uv` environment and smoke test.
- Add platform-independent config using `platformdirs`; no `/home/sisir` paths in committed code.
- Add `voice-agent doctor` with OS, CPU, RAM, GPU/backend availability, audio/browser status and service health.
- Keep user-specific paths in local config ignored by Git.

**Done when:** project tests run, doctor works without models, and no machine-specific path is required.

### Phase 1 — Model catalogue, discovery and installation

- Define catalogue schema and local registry.
- Implement `models list`, `models scan`, `models add --path`, `models add --dir`, `models add --hf-snapshot`, and `models verify`.
- `--path` means one exact artifact; `--dir` scans only the selected directory and reports ambiguous candidates; `--hf-snapshot` resolves a local Hugging Face snapshot without requiring users to copy nested cache files.
- Check documented Hugging Face cache paths and relevant environment variables; do not scan the entire disk.
- Implement pinned Hugging Face downloads with progress, cancellation, resume, checksum verification and license display.
- Verify that the existing Handy Parakeet snapshot is reused through the Hub cache rather than duplicated.
- Implement Kokoro connect mode and a managed setup mode that delegates to `kokoro-reader`.

**Done when:** one test path uses the existing Parakeet cache, another test path registers an arbitrary local file, and a clean machine can install the supported model assets through the manager.

### Phase 2 — Independent STT and TTS provider tests

- Pin and test `transcribe-cpp` plus its matching native provider package.
- Load the Parakeet GGUF through the public Python API; test with a known 16 kHz mono WAV fixture.
- Test the existing Silero GGUF through the supported VAD API. If not supported, defer VAD or use a separately supported VAD provider.
- Implement the Kokoro HTTP provider against `/health`, `/v1/audio/voices` and `/v1/audio/speech`.
- Test streaming response parsing, odd-byte handling for int16 PCM, cancellation and server disconnect behavior.
- Record startup time, peak RAM and inference time.

**Done when:** STT and TTS work independently without importing Handy's GUI or hard-coded Handy library paths.

### Phase 3 — First real voice loop (push-to-talk)

- Build browser microphone capture and speaker playback.
- Start with push-to-talk/manual end-of-turn.
- Pipeline: record -> normalize/resample -> Parakeet -> echo the transcript -> Kokoro -> browser playback.
- Add a simple visible transcript and status state.

**Done when:** a new machine can configure the models and speak a phrase, see the transcript, and hear it read back.

### Phase 4 — LLM streaming and sentence TTS

- Add `echo` backend for deterministic offline tests.
- Add one text LLM provider (OpenAI-compatible streaming first).
- Parse token/text deltas, use a sentence chunker, and send complete speakable chunks to Kokoro.
- Preserve the complete textual transcript independently from spoken/audio chunks.

**Done when:** Kokoro starts speaking before the full LLM answer completes.

### Phase 5 — VAD, continuous listening and barge-in

- Add Silero VAD or another selected VAD provider.
- Add pre-roll audio buffer and hysteresis-based turn detector.
- Keep audio capture active while the assistant speaks.
- Implement cancellation across LLM stream, Kokoro HTTP stream, queued TTS chunks and speaker playback.
- Start with headphones and a push-to-talk fallback. Add echo cancellation / more adaptive interruption handling only after basic barge-in works.
- Track which text was actually played; interrupted conversation history should not claim the user heard text that was still queued.

**Done when:** the user can interrupt the assistant without stale audio continuing or losing the beginning of the new utterance.

### Phase 6 — Modular reasoning, company integrations and coding agents

- Add a second reasoning backend (for example, an OpenAI-compatible endpoint) to prove that reasoning is replaceable.
- Add one company-style knowledge connector (a mock/local RAG HTTP API first) that returns source-attributed chunks; later connect a real third-party RAG endpoint.
- Add one typed action connector (a mock order/ticket API or OpenAPI adapter) with scoped credentials, timeout and read-only policy first.
- Add one MCP client integration for external tools/context; do not make MCP mandatory for every connector.
- Add a separate external-agent adapter for Claude Code or Codex first; add Cursor only after its supported CLI/API contract is verified.
- Require an explicit workspace, permission profile and human approval for sensitive file writes, shell operations, deletes and external messages.
- Normalize events from both reasoning backends and external agent runtimes, while preserving their semantic differences.

**Done when:** one agent profile can use a selected reasoner, company-style RAG connector and typed API tool; a separate coding profile can delegate to one external coding agent with visible tool activity and approvals.

### Phase 7 — Cross-platform CI and packaging

- CI matrix: Linux x86_64, Windows x86_64, macOS arm64; add Intel macOS if desired after runtime validation.
- Normal CI uses synthetic PCM/WAV fixtures, fake devices/providers and mocked HTTP/WebSocket streams; it must not require a physical microphone/speaker, GPU, Hugging Face login or multi-hundred-megabyte model downloads.
- Test CPU backend everywhere first. Test Vulkan on supported Linux/Windows machines and Metal on Apple Silicon when available.
- Test Kokoro Lite on each OS using its documented setup path.
- Verify microphone permissions, browser audio, model cache path and cancellation on each OS.
- Publish application code and runtime dependencies separately from model weights. A setup wizard downloads models only after the user selects them and accepts the displayed license.

**Done when:** clean-machine install guides exist for all three OS families and the same functional tests pass on all supported CI runners.

---

## 9. Recommended project structure

```text
saylo/
├── frontend/
│   └── React + TypeScript UI
├── src/voice_agent/
│   ├── api/                 # FastAPI and WebSocket routes
│   ├── orchestrator/        # session, turn, cancellation state machine
│   ├── audio/               # normalization, resampling, queues, browser protocol
│   ├── models/              # catalogue, registry, discovery, downloader, verifier
│   ├── providers/
│   │   ├── stt/             # Parakeet / future STT providers
│   │   ├── vad/             # Silero / future VAD providers
│   │   ├── tts/             # Kokoro / future TTS providers
│   │   ├── reasoning/       # chat LLM backends with tool-call events
│   │   └── external_agents/ # Claude Code / Cursor / Codex adapters
│   ├── connectors/
│   │   ├── knowledge/       # company RAG / search / document connectors
│   │   └── tools/           # REST / OpenAPI / MCP / application actions
│   ├── transports/          # WebSocket, CLI, future WebRTC/SIP
│   ├── deployment/          # local daemon / remote service config
│   ├── runtime/             # worker/sidecar lifecycle and health checks
│   ├── config.py
│   └── cli.py
├── model_catalog/            # versioned metadata only; never model binaries
├── scripts/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/             # short redistributable test audio
├── docs/
│   ├── architecture.md
│   ├── model-management.md
│   ├── platform-support.md
│   └── learning-notes.md
├── pyproject.toml
└── README.md
```

Keep real model files, user paths, API keys and recorded audio out of the repository.

---

## 10. Explicit real-time protocol and audio behavior

Browser barge-in requires coordinated cancellation across the client and backend. Cancelling a Python task alone cannot immediately stop audio already queued in the browser's Web Audio graph.

### 10.1 Turn and sequence identifiers

Every user turn and assistant response should have a `session_id`, `turn_id` and monotonically increasing `sequence` (or chunk index). Every outgoing audio chunk carries its turn ID and media format. The client discards late chunks belonging to a cancelled or superseded turn.

Suggested control events:

```json
{"type":"playback.cancel","session_id":"s1","turn_id":"t7"}
{"type":"turn.cancel","session_id":"s1","turn_id":"t7","reason":"barge_in"}
{"type":"audio.chunk","session_id":"s1","turn_id":"t8","sequence":1,"sample_rate":24000,"channels":1,"encoding":"pcm_s16le","data":"..."}
```

The browser must immediately stop/clear active Web Audio sources on `playback.cancel`, clear queued chunks for that turn, and send a `playback.cancelled` acknowledgement. The server separately cancels the LLM/agent run, active TTS HTTP stream and pending audio production. Use idempotent cancellation and ignore late events for cancelled turns. Do not rely on a server-side queue clear alone: audio already delivered to the browser must be stopped by the client.

### 10.2 Audio capture, resampling and backpressure

- Prefer `AudioWorklet` for browser capture; do not use deprecated `ScriptProcessorNode` for the primary path.
- Capture the actual input sample rate, downmix to mono as needed, and resample the samples to 16 kHz float32 before sending to the Parakeet provider (or send source-rate PCM plus metadata and resample server-side). Never relabel 48 kHz samples as 16 kHz.
- Use a tested windowed-sinc/polyphase resampler for quality; linear interpolation may be offered only as a simple initial implementation if its quality and CPU cost are measured.
- Use bounded queues on both client and server. Define an explicit policy for queue overflow: drop stale input frames or apply backpressure; never allow indefinite latency growth.
- For TTS playback, cap queued audio duration. On cancellation, discard every queued chunk belonging to the cancelled turn.
- Keep codec/sample-rate/channel/endianness metadata explicit in every audio stream contract.

### 10.3 Testing and benchmark strategy (no hardware required in normal CI)

Normal CI must not require a microphone, speaker, GPU, Hugging Face access or large model downloads.

- Use short synthetic PCM/WAV fixtures or generated test signals committed under a suitable license.
- Inject fake microphone/speaker interfaces and fake STT, VAD, LLM, agent, RAG and TTS providers.
- Mock HTTP and WebSocket streams, including partial chunks, disconnects, timeouts and out-of-order late events.
- Test cancellation races: client playback stops immediately, server-side generation is cancelled, and stale audio/text is ignored.
- Keep real-model integration tests opt-in (developer machine or scheduled/self-hosted runner); test model download/cache behavior with a temporary local HTTP repository or mocked Hub client.
- Keep GPU, device and latency benchmarks as separate manual/opt-in jobs. Record hardware and runtime details with benchmark results.

## 11. Agent profile configuration

Agent profiles compose independent modules. They should be data configuration, not custom Python subclasses for every customer.

```yaml
id: company-support
reasoning:
  kind: chat_model
  provider: anthropic_api
knowledge:
  - id: internal-rag
    provider: http_rag
    base_url: ${COMPANY_RAG_URL}
    credential_ref: company-rag-token
    timeout_seconds: 8
tools:
  - id: customer-api
    provider: openapi
    spec: ./integrations/customer-api.yaml
    credential_ref: customer-api-token
    permissions: [read]
voice:
  stt: parakeet-local
  tts: kokoro-local
transport:
  enabled: [websocket]
deployment:
  mode: local
policy:
  require_approval_for: [write, delete, external_message]
```

A coding-agent profile may instead use `reasoning.kind: external_agent` and select `claude_code` or another supported agent runtime with a fixed workspace and stricter command/file permissions. A phone-support profile may enable a telephony transport later. Profiles must validate that their selected providers expose the capabilities the profile requires.

## 12. Configuration example

Use platform-independent IDs and environment overrides, not machine-specific paths in source code.

```toml
[models.stt]
provider = "transcribe_cpp"
model_id = "parakeet-unified-en-0.6b-q8"
# Optional explicit override; otherwise use registry/discovery.
model_path = ""
backend = "auto"

[models.vad]
provider = "transcribe_cpp_vad"
model_id = "silero-vad-v6.2"
model_path = ""
enabled = false

[models.tts]
provider = "kokoro_http"
base_url = "http://127.0.0.1:8880"
voice = "af_heart"
speed = 1.0

[llm]
provider = "echo"

[audio]
mode = "push_to_talk"
input_sample_rate = 16000
```

A blank `model_path` means resolve the chosen `model_id` through the local registry/catalogue; it does not mean guess a hard-coded home directory. `--path` registers one exact file; `--dir` scans only that selected directory for catalogue-supported filenames/metadata and must report ambiguity rather than silently choose one; `--hf-snapshot` accepts a local Hugging Face snapshot directory. The user may still need to select the model ID/variant if a directory contains multiple candidates.

---

## 13. Important risks and design changes from the earlier plan

| Earlier-plan item | Risk | Revised decision |
|---|---|---|
| Load `/usr/lib/Handy/libtranscribe.so.0.6` first | Linux-only, bundled implementation, ABI coupling | Use the official Python binding/native provider normally; keep Handy library as an optional Linux experiment |
| Use fixed `~/.cache/...` paths | Breaks on Windows/macOS and other users | User-selected path + known cache discovery + platformdirs + Hugging Face Hub APIs |
| Install a second Parakeet copy | Wastes disk and can drift versions | Reuse shared Hugging Face cache at a pinned revision |
| Assume every `.gguf` is usable | GGUF does not guarantee architecture/runtime compatibility | Model catalogue declares exact supported architecture and runtime |
| Treat ONNX and GGUF as interchangeable | Different formats and execution ecosystems | Separate STT/TTS provider implementations |
| Require local `sounddevice` for main UI | Adds PortAudio/device/permission differences across OSes | Browser audio is the default; native audio is optional |
| Add continuous VAD/barge-in immediately | Echo, false interruptions and cancellation races obscure basic failures | Push-to-talk MVP first; VAD and barge-in later |
| Use a single text iterator for all agents | Coding agents emit tool events, approvals and errors as well as text | Structured agent event protocol |
| Store only an `[interrupted]` text marker | History may include text not actually heard | Track played audio/text offsets and truncate spoken history appropriately |
| Assume GPU support is uniform | CUDA, Vulkan and Metal availability differ | CPU baseline plus capability-detected optional acceleration |
| Bundle all model weights in app installer | Large installer, model licensing and frequent model updates | Separate application/runtime release from opt-in model download |

### Additional streaming note

Parakeet Unified supports buffered streaming, but streaming does not mean zero-lookahead transcription. Its upstream model documentation describes multiple left/chunk/right context settings; the default high-accuracy configuration has about 2.08 seconds of lookahead. Benchmark the lower-latency configurations and choose based on the accuracy/latency trade-off. Do not promise instant partial transcripts without measuring the selected configuration.

### Additional barge-in note

VAD alone cannot reliably distinguish a user's interruption from the assistant's own voice leaking from speakers into the microphone. Begin with headphones or push-to-talk. Later add acoustic echo cancellation or an adaptive interruption detector. A threshold tweak by itself is not a robust echo-cancellation solution.

---

## 14. Security, privacy and licensing

- Bind local services to `127.0.0.1` by default. Do not expose unauthenticated model APIs to a LAN or the public Internet.
- If remote access is added, require authentication, TLS and explicit network configuration.
- The voice UI should clearly indicate whether audio/text stays local or is sent to a cloud LLM/coding agent.
- Keep provider keys out of frontend code, logs and committed config.
- Do not save microphone recordings by default. Make diagnostics opt-in and redact secrets.
- Download over HTTPS, pin model revisions, verify SHA-256 hashes, and show the model's source and license before installation.
- Track licenses separately: `transcribe.cpp` software, Parakeet model weights, Kokoro model weights, Kokoro server software, and other dependencies have distinct licenses. The Parakeet Unified model card identifies the NVIDIA Open Model License; Kokoro-82M identifies Apache-2.0. Review the actual model and software license terms before redistribution or commercial use.

---

## 15. Acceptance criteria for the first portable release

A clean install on Linux, Windows and macOS should be able to:

1. Run `voice-agent doctor` without any model installed.
2. Discover the Parakeet model in a known Hugging Face cache or register it through a manually selected path.
3. Download the pinned Parakeet model when the user chooses to do so.
4. Connect to an existing Kokoro server or install/start the Kokoro Lite service.
5. Run STT and TTS smoke tests independently.
6. Complete a push-to-talk voice round trip.
7. Work on CPU without a supported GPU.
8. Report clear errors for missing models, unsupported formats, wrong runtime versions, microphone permission problems and unavailable services.
9. Avoid duplicating model files when a compatible cached version already exists.
10. Keep the model artefacts and user data outside the Git repository.

---

## 16. Portable release work

For the current learning step, follow [the learning tracker](docs/learning/progress.md). It starts with a CPU WAV-to-text experiment and builds up to a working voice loop. The portable release brings together these pieces:

1. Add `platformdirs`, configuration and a `doctor` command.
2. Implement the model catalogue and local registration format.
3. Test `transcribe-cpp==0.6.0` using the existing Parakeet GGUF, without setting `TRANSCRIBE_LIBRARY` to Handy's shared library.
4. Test the exact existing Silero GGUF through the package's VAD API; keep VAD disabled if this is not validated.
5. Implement a Kokoro HTTP adapter and verify `/health`, voices and streaming speech.
6. Build a push-to-talk browser UI and a simple Parakeet-to-Kokoro echo loop.
7. Add model downloads and clean-machine setup before implementing advanced barge-in.

Use the tested learning steps to inform the runtime and model management needed for the portable release.

---

## 17. Research references

- `transcribe.cpp`: https://github.com/handy-computer/transcribe.cpp
- Parakeet Unified model/runtime notes: https://github.com/handy-computer/transcribe.cpp/blob/main/docs/models/parakeet-unified-en-0.6b.md
- Windows build guide: https://github.com/handy-computer/transcribe.cpp/blob/main/docs/build-windows.md
- Python package: https://pypi.org/project/transcribe-cpp/0.6.0/
- Hugging Face Hub download guide: https://huggingface.co/docs/huggingface_hub/en/guides/download
- Hugging Face cache guide: https://huggingface.co/docs/huggingface_hub/en/guides/manage-cache
- Kokoro-82M model card and license: https://huggingface.co/hexgrad/Kokoro-82M
- Existing Kokoro project: https://github.com/mehedithedue/read-me-kokoro
- Existing Kokoro server guide: https://github.com/mehedithedue/read-me-kokoro/blob/main/docs/server-guide.md
- Existing Kokoro engine guide: https://github.com/mehedithedue/read-me-kokoro/blob/main/docs/engines.md
- Voice-agent turn/interruption reference: https://docs.livekit.io/agents/logic/turns/
- Model Context Protocol specification (tools/resources/prompts and protocol boundaries): https://modelcontextprotocol.io/specification/2026-07-28
- MCP architecture overview: https://modelcontextprotocol.io/docs/learn/architecture
- Agent2Agent protocol (future remote-agent interoperability): https://a2a-protocol.org/
- LiveKit architecture reference (real-time transport, agents, SDKs and telephony): https://docs.livekit.io/intro/about/


---

## 18. Review of external plan feedback (Gemini)

The following recommendations were reviewed and incorporated where appropriate:

1. **Scope control:** accepted. v0.1 is the portable core voice harness; v0.2 adds modular agent/knowledge/tool integrations; v0.3 adds multi-transport, telephony and deployment hardening. Keep extensibility in the architecture without trying to ship every adapter immediately.
2. **Browser barge-in protocol:** accepted. Added session/turn IDs, sequence numbers, explicit playback/turn cancellation events, immediate client-side Web Audio cancellation, stale-chunk rejection, resampling rules and bounded-queue policies.
3. **Async versus synchronous providers:** accepted with a qualification. Keep the API/orchestrator async, but put blocking inference into a bounded worker thread or a long-lived worker process depending on GIL behavior, thread safety, memory use and benchmarks. Do not choose a process per request.
4. **BYOM directory ergonomics:** accepted. Support exact `--path`, selected `--dir`, and local Hugging Face snapshot directory registration. Directory discovery must validate known model metadata/filenames and report ambiguity; it must not guess or recursively scan the whole disk.
5. **Hardware-independent CI:** accepted. Use synthetic audio, fake providers, mocked HTTP/WebSocket streams and deterministic cancellation tests in ordinary CI. Keep real-model, microphone, GPU and performance checks opt-in or on self-hosted runners.

Additional architecture clarification beyond the feedback: keep reasoning backends, external agent runtimes, knowledge/RAG connectors, action/tool connectors, transports and deployment targets as separate extension points. This is what enables a company to plug in its own RAG/API, use Claude Code/Cursor as an external agent, or run the harness on a VPS without confusing these fundamentally different roles.
