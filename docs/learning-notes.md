# Learning Notes

Short, plain-English notes on concepts learned while building Saylo.

The step-by-step story lives in `docs/learning/`. This file keeps one sentence per new concept. The checklist of what is done is `docs/learning/progress.md`.

- **Model reuse:** Saylo can point `transcribe-cpp` at the existing Parakeet GGUF, and the native runtime can map its weights directly from that file.
- **PCM:** PCM samples represent the amplitude of the sound at regular intervals.
- **Downmixing:** Averaging a WAV's channels produces the single channel Parakeet expects.
- **Resampling:** Converting 44.1 kHz audio to 16 kHz changes the number of samples while preserving the clip's playback duration.
- **Audio capture in memory:** FFmpeg can write raw PCM to a pipe so Saylo can transcribe an utterance without creating a recording file.
- **Speech over HTTP:** Saylo sends a sentence as JSON and receives speech samples as raw audio bytes.
- **WAV container:** A WAV header tells a player how to interpret the PCM bytes, including their sample rate, bit depth, and channel count.
- **Chat messages:** An LLM API takes a list of role-tagged messages (system, user, assistant), and the model remembers nothing between calls unless earlier turns are sent again.
- **System prompt:** Standing instructions in the system message shape every reply; for voice they ask for short, plain sentences without markdown.
- **Streaming with server-sent events:** A streaming LLM response arrives as `data: {…}` lines, each carrying a small text piece; the provider SDK parses them for us.
- **Time to first token:** The delay before the first piece of the reply arrives is the wait a voice user actually feels.
- **LLM library over hand-written HTTP:** Pydantic AI gives one API over many providers, chosen by a model string like `google:…` or `ollama:…`, so Saylo doesn't maintain its own provider plumbing.
- **Test doubles for LLMs:** A fake model driven by a Python function (`FunctionModel`) lets tests run the real agent code with no network.
- **Model, engine, backend:** The model file holds the weights, the engine (`transcribe-cpp`) runs them, and the backend (CPU or a GPU API) is the hardware doing the maths.
- **GGUF metadata:** A GGUF file records which model family it is, so one engine can load Parakeet, Whisper and others without being told.
- **Quantization:** `Q8_0` stores weights in about 8 bits instead of 32, making the file about four times smaller with almost no accuracy loss.
- **CPU as the baseline:** Every computer has a CPU, while GPU support depends on vendor and drivers, so GPU use is opt-in.
- **Pinned, verified downloads:** Asking for an exact revision lets the shared Hugging Face cache reuse files, and a SHA-256 check proves the file is the expected one.
- **AGENTS.md and Agent Skills:** One `AGENTS.md` instructs every coding agent; skills in `.agents/skills/` follow a shared format, and third-party skills are pinned in a lock file like other dependencies.
