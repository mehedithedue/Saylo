# Learning path

Read these in order. Each writeup describes something that was built and actually run, with the real commands and output, and ends with three questions to check your understanding.

| # | Read | You will understand |
|---|---|---|
| 0 | [Project overview](00-project-overview.md) | The ears → brain → mouth pipeline and what runs where |
| 1 | [Speech-to-text](01-speech-to-text.md) | PCM samples, downmixing, resampling to 16 kHz, running Parakeet, the microphone path |
| 2 | [Text-to-speech](02-text-to-speech.md) | Asking a Kokoro server for speech, raw PCM vs a WAV file |
| 3 | [LLM integration](03-llm-integration.md) | Chat messages, system instructions, streaming, time to first token, Pydantic AI |
| 4 | [Models and hardware](models-and-hardware.md) | Model vs engine vs backend, GGUF, quantization, why CPU is the default, pinned downloads |

Then, for the bigger picture:

- [Setup](../setup.md): install and configure Saylo on any computer.
- [Architecture](../architecture.md): how each part is chosen and where Whisper, another engine, or another LLM would plug in.
- [Learning notes](../learning-notes.md): one sentence per concept, handy for revision.
- [Progress](progress.md): what is done and what comes next.

## Try it yourself while reading

Every command in the writeups can be re-run from the repository root. With the default model downloaded (`uv run --locked voice-agent models download`), this reproduces the first example:

```bash
mkdir -p tmp
ffmpeg -hide_banner -loglevel error -y -f lavfi \
  -i "flite=text='Turn on the kitchen light.':voice=slt" -ar 44100 -ac 2 tmp/saylo-step1.wav
uv run --locked voice-agent transcribe tmp/saylo-step1.wav
# Turn on the kitchen light
```

The text-to-speech examples also need a Kokoro server ([setup, step 3](../setup.md#3-text-to-speech-run-a-kokoro-server)). The LLM examples work offline with the `echo` model, or with a real provider set in `.env`.
