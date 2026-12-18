# LLM integration

## What We Built

`voice-agent ask "…"` sends typed text to a chat LLM and prints the reply as it arrives. It does not use audio. The LLM is the "brain" in the middle of the pipeline. Here it is tested on its own, the same way Milestones 1 and 2 tested the ears (Parakeet) and the mouth (Kokoro).

Saylo does not talk to LLM vendors directly. It uses **[Pydantic AI](https://pydantic.dev/pydantic-ai)**, a well-maintained open-source library from the Pydantic team. It gives one Python API over Gemini, OpenAI, Anthropic, Ollama, Groq, OpenRouter, and others. A model is chosen with one string:

```text
SAYLO_LLM_MODEL=google:gemini-4-hydrogen     # Gemini (verified)
SAYLO_LLM_MODEL=openai:gpt-4o-mini           # OpenAI
SAYLO_LLM_MODEL=ollama:llama3.2              # local Ollama, no cloud
SAYLO_LLM_MODEL=echo                         # offline fake model for tests
```

## The Big Picture

```text
typed text ─► stream_reply() ─► Pydantic AI Agent ─► provider SDK (google-genai, openai…)
                  │                (instructions +            │
                  │                 your message)             ▼
   printed piece by piece ◄──── stream_text(delta=True) ◄── streamed reply from the model
```

## What Happens Step by Step?

1. The CLI reads your text and the optional `--llm` flag. `resolve_model()` uses the flag, else `SAYLO_LLM_MODEL`, else `echo`.
2. `stream_reply()` creates a Pydantic AI `Agent` with the model and Saylo's **voice instructions** (the system prompt).
3. `agent.run_stream_sync(text, timeout=60)` sends the request. For `google:…`, Pydantic AI uses Google's official `google-genai` SDK, which reads `GOOGLE_API_KEY` from the environment.
4. `result.stream_text(delta=True, debounce_by=None)` yields each new piece of text the moment it arrives.
5. The CLI prints each piece immediately, so you see the answer grow.
6. Any failure becomes one readable line, such as a missing key, an unknown model, HTTP 429, or a timeout.

## Important Concepts

**Chat messages and roles.** An LLM API takes a list of messages, each with a role. `system` (Pydantic AI calls these *instructions*) gives standing rules. `user` is what the person said. `assistant` is what the model said earlier. The model remembers nothing between calls: each request carries everything it needs. *Analogy:* briefing a new contractor every morning. They remember nothing from yesterday unless you hand them the notes.

**Why voice instructions matter.** Models like markdown: bullet points, `**bold**`, code blocks. Kokoro would read those symbols aloud. The instructions ask for 1–3 short, plain, speakable sentences.

**Streaming.** Without streaming, you wait for the whole answer. With streaming, the provider sends small pieces as they are generated. Under the hood that is server-sent events, which the provider SDK parses for us. *Why we need it:* in Milestone 4, Saylo can start speaking the first sentence while the model writes the second. *Analogy:* a waiter bringing each dish when it's ready instead of waiting for the whole table.

**Time to first token (TTFT).** This is how long until the first piece arrives, and it is the wait a voice user actually feels. Measured on the Gemini free tier, it **varies a lot from call to call**: 2.7 s in one run, while another whole answer took about 11 s.

**Library vs. hand-written client.** The first version of this milestone hand-wrote an HTTP client and SSE parser. It worked, but it meant owning code that well-maintained libraries already provide and test. Every serious voice framework (LiveKit Agents, Pipecat) builds on maintained provider SDKs. Pydantic AI was chosen over the alternatives (see [the work log](../work-log.md#why-pydantic-ai)) because it covers today's need, streaming text from many providers, and the later plan: tool calling, MCP, structured output, and human approval.

**Provider-specific keys.** There is no Saylo-specific API key. Each provider reads its standard variable (`GOOGLE_API_KEY`, `OPENAI_API_KEY`, `OLLAMA_BASE_URL`), and `uv run --env-file .env` loads them from the gitignored `.env`.

**Test doubles.** Pydantic AI ships `FunctionModel`, a fake model driven by a Python function. Saylo's `echo` model is one of these, so tests exercise the real Agent code path without any network. Setting `models.ALLOW_MODEL_REQUESTS = False` in the tests makes any accidental real call fail loudly.

## Understanding the Code

[`llm.py`](../../src/voice_agent/llm.py) is about 60 lines. The heart is (type hints removed for reading):

```python
def stream_reply(user_text, model=None, timeout=60.0):
    if not user_text.strip():
        raise ValueError("Enter something to ask the LLM.")
    agent = Agent(resolve_model(model), instructions=VOICE_INSTRUCTIONS)
    try:
        with agent.run_stream_sync(user_text, timeout=timeout) as result:
            yield from result.stream_text(delta=True, debounce_by=None)
    except RunTimedOut as error:
        raise RuntimeError(f"The LLM did not finish within {timeout:g} seconds; try again.") from error
```

- It is a **generator**: callers get pieces, not one string. Milestone 4 will cut these pieces into sentences for Kokoro.
- `delta=True` yields only *new* text. The default would repeat the full text so far each time.
- `debounce_by=None` passes each piece through immediately. The default groups pieces for 0.1 s, which adds latency we don't want for voice.
- `timeout` bounds the *whole* run, including the time spent consuming the stream.

The offline echo model is a Pydantic AI `FunctionModel` (simplified):

```python
async def _echo_stream(messages, info):
    user_text = ...  # last UserPromptPart in the message list
    for index, word in enumerate(f"You said: {user_text}".split(" ")):
        yield word if index == 0 else f" {word}"

ECHO_MODEL = FunctionModel(stream_function=_echo_stream, model_name="echo")
```

Two environment defaults are set before importing Pydantic AI: `PYDANTIC_AI_NO_BANNER=1` and `PYDANTIC_AI_NO_VERSION_CHECK=1`. Otherwise the library prints a promo banner and checks the internet daily for a new version, which doesn't fit a local-first tool. `setdefault` means you can still override them.

Errors need no special code: every Pydantic AI error (`ModelHTTPError`, `UserError`, …) is a `RuntimeError`, which `cli.py` already prints as `voice-agent: …`.

[`tests/test_llm.py`](../../tests/test_llm.py) has 6 tests: echo streaming, blank input, model selection precedence, instructions reaching the model with deltas streamed, a stalled model hitting the timeout, and a provider HTTP 429 surfacing as an error. [`tests/test_cli.py`](../../tests/test_cli.py) checks the `ask` command's output, its one-line errors, and that Ctrl+C exits cleanly (`voice-agent: cancelled`, exit code 130).

## Real Example

`.env` (key hidden):

```text
SAYLO_LLM_MODEL=google:gemini-4-hydrogen
GOOGLE_API_KEY=<hidden>
```

```bash
uv run --env-file .env --locked voice-agent ask "In one sentence, what is speech-to-text?"
```

```text
Speech-to-text is a technology that listens to spoken words and automatically converts them into written text.
```

That run took 12.1 s wall time. Only 0.6 s of it is Saylo starting up, measured with the offline `echo` model.

A timed streaming run with "Give me two short tips for sleeping better.":

```text
[ 2.71s] 'Try going to bed'
[ 2.78s] ' and waking up at the same time every day, even on weekends. You can also improve your rest by putting away bright screens like your phone'
[ 2.83s] ' at least thirty minutes before you go to sleep.'
total 2.84s
```

Notice that the pieces do **not** line up with sentences. The second piece ends mid-sentence at "your phone". Milestone 4 needs a sentence splitter for exactly that reason.

Missing key, a clear message from Pydantic AI:

```text
voice-agent: Set the `GOOGLE_API_KEY` environment variable or pass it via `GoogleProvider(api_key=...)` to use the Gemini API. …
```

Offline: `uv run --locked voice-agent ask "turn on the kitchen light"` prints `You said: turn on the kitchen light`. Tests: `14 passed` at the time (22 after the models-and-hardware step).

## What Could Go Wrong?

- **`Set the GOOGLE_API_KEY …`**: you forgot `--env-file .env`, or the key variable name doesn't match the provider.
- **Unknown model or provider prefix**: Pydantic AI v2 prefixes are `google:`, `openai:` (the Responses API), `openai-chat:`, `anthropic:`, `ollama:`, `groq:`, `openrouter:`, and so on.
- **HTTP 429**: free-tier rate limit or quota. Wait, or change the model or tier.
- **`The LLM did not finish within 60 seconds`**: the provider stalled. Retry.
- **Slow first word**: Gemini latency varies from call to call (2.7 s to ~11 s observed). Milestone 6 will look at latency.
- **Privacy:** cloud providers receive your words. On Gemini's free tier, prompts may be used by Google. Use `echo` or `ollama:` for anything private.

## What I Should Remember

- An LLM call takes role-tagged messages, and the model remembers nothing between calls.
- Instructions (the system prompt) shape replies for the ear.
- Use a maintained library (Pydantic AI) instead of hand-writing provider HTTP.
- One model string such as `google:…` or `ollama:…` switches providers, and each provider uses its own standard key variable.
- `stream_text(delta=True, debounce_by=None)` gives new pieces as soon as they arrive, and pieces are not sentences.
- Fake models (`FunctionModel`) let tests run the real code path offline.

## Check Your Understanding

1. If you run `voice-agent ask` twice, will the second call know what you asked first? Why?
2. Why does Saylo pass `debounce_by=None`?
3. Why was the hand-written HTTP client replaced?

### Answer key

1. No. Each call sends only the instructions and the new message. Memory means resending earlier turns (Milestone 6).
2. The default groups pieces for 0.1 s before yielding. For voice we want each piece as soon as it exists.
3. Maintained libraries already handle many providers, streaming formats, errors, and retries, and they get fixes. Pydantic AI also brings tool calling, MCP, and approvals, which later milestones need, so we don't reinvent them either.

## Next Step

Milestone 4 connects everything: microphone → Parakeet → `stream_reply` → sentence splitter → Kokoro → speaker. The new pieces are a small sentence chunker and playing Kokoro's audio through the speakers.
