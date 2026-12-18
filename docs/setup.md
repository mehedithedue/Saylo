# Setting up Saylo

Saylo runs on an ordinary computer: an old laptop, a new laptop, or a desktop. **No GPU is needed.** Everything runs on the CPU by default, and a GPU, if you have one, is an optional speed-up.

There are three parts, and each one can be swapped for something else:

| Part | Default (works out of the box) | Your own choice |
|---|---|---|
| Speech-to-text (STT) | Parakeet Unified English 0.6B, downloaded by Saylo | Any model file `transcribe-cpp` can load, via `SAYLO_STT_MODEL` |
| Text-to-speech (TTS) | A local Kokoro server on port 8880 | Another Kokoro-compatible server, via `SAYLO_TTS_URL` |
| LLM | `echo` (offline, just repeats you) | Gemini, OpenAI, a local Ollama model, … via `SAYLO_LLM_MODEL` |

## 1. Install Saylo

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the right Python for you.

```bash
git clone <this repository> saylo
cd saylo
uv sync --locked
uv run --locked voice-agent --help
```

## 2. Speech-to-text: get a model

**Beginner path:** download the recommended model. Saylo shows its size, source, and license, and asks before downloading.

```bash
uv run --locked voice-agent models download
```

```text
Parakeet Unified English 0.6B (Q8_0)
  size:    697 MiB
  source:  https://huggingface.co/handy-computer/parakeet-unified-en-0.6b-gguf (revision 843b1b175ace)
  license: NVIDIA Open Model License — https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/
Download it into the Hugging Face cache? [y/N]
```

The file goes into the shared Hugging Face cache (by default `~/.cache/huggingface/hub`, which is `C:\Users\<you>\.cache\huggingface\hub` on Windows; `HF_HOME` or `HF_HUB_CACHE` move it). If another app already downloaded the same file there, Handy for example, Saylo reuses it instead of downloading it again. After downloading, Saylo checks the file's SHA-256 hash.

**Your own model:** point Saylo at the file, and it is used where it is, never copied:

```bash
uv run --locked voice-agent transcribe recording.wav --model /path/to/model.gguf
# or once, in .env:  SAYLO_STT_MODEL=/path/to/model.gguf
```

`uv run --locked voice-agent models list` shows the catalogue and what is downloaded.

## 3. Text-to-speech: run a Kokoro server

Saylo talks to Kokoro over HTTP, so the speech model runs in its own process. Use any server that speaks Kokoro's API:

- [read-me-kokoro / kokoro-reader](https://github.com/mehedithedue/read-me-kokoro): a small CPU "Lite" server. Run `./kokoro-reader setup` once, then `./kokoro-reader start --engine lite`. See its [server guide](https://github.com/mehedithedue/read-me-kokoro/blob/main/docs/server-guide.md).
- [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI): CPU and GPU images.

Both listen on `http://127.0.0.1:8880` by default, which is Saylo's default. Check it with:

```bash
uv run --locked voice-agent speak "Hello from Saylo."   # writes tmp/saylo-speech.wav
```

## 4. LLM: pick a brain (optional)

Without settings, Saylo uses the offline `echo` model. For a real LLM, copy the example settings and fill in one provider:

```bash
cp .env.example .env      # .env is gitignored; your key stays on your machine
# edit .env, e.g.:
#   SAYLO_LLM_MODEL=google:gemini-4-hydrogen
#   GOOGLE_API_KEY=...
uv run --env-file .env --locked voice-agent ask "Hello!"
```

For a fully local setup with no cloud, install [Ollama](https://ollama.com), pull a small model, and set `SAYLO_LLM_MODEL=ollama:<model>` and `OLLAMA_BASE_URL=http://127.0.0.1:11434/v1`.

## All settings

| Variable | Default | Meaning |
|---|---|---|
| `SAYLO_STT_MODEL` | `parakeet-unified-en-0.6b` | Catalogue ID or a path to a model file |
| `SAYLO_STT_BACKEND` | `cpu` | `cpu` works everywhere. `auto` uses a GPU if usable. Or name one: `vulkan`, `metal`, `cuda`, `rocm` |
| `SAYLO_TTS_URL` | `http://127.0.0.1:8880` | Kokoro-compatible TTS server |
| `SAYLO_TTS_VOICE` | `af_heart` | Voice ID (the server lists them at `/v1/audio/voices`) |
| `SAYLO_LLM_MODEL` | `echo` | Pydantic AI model string |

A command-line flag (`--model`, `--backend`, `--server`, `--voice`, `--llm`) always wins over the environment.

## Hardware notes

- **CPU is the baseline.** Every feature works without a GPU.
- **GPU speed-up (optional):** `SAYLO_STT_BACKEND=auto` lets the speech engine use Vulkan, Metal, or CUDA when it finds a usable device, and falls back to the CPU when it doesn't. Naming a backend (for example `vulkan`) fails with a clear error if it's missing.
- **Smaller machines:** the default model maps about 700 MiB of weights into memory. `transcribe-cpp` also loads much smaller GGUF models, such as Whisper base.en (81 MiB) or Parakeet TDT-CTC 110M (129 MiB). They are not in Saylo's catalogue yet because they haven't been tested with Saylo, but you can try one today by passing its file path.
- **What has been verified so far:** Linux x86_64 on CPU (and with `auto` on a Vulkan GPU). Windows and macOS have not been tested yet; no blocker is known for `transcribe`, `speak`, and `ask`. The `listen` command currently records through FFmpeg's PulseAudio input, so it is Linux-only for now.

## Troubleshooting

| Message | Fix |
|---|---|
| `Model '…' is not downloaded yet` | Run the `voice-agent models download …` command it prints |
| `Model file does not exist` | Check the path in `--model` / `SAYLO_STT_MODEL` |
| `Could not reach Kokoro at …` | Start the TTS server, or fix `SAYLO_TTS_URL` |
| `Set the GOOGLE_API_KEY environment variable…` | Add the key to `.env` and run with `--env-file .env` |
| `Unknown STT backend` | Use one of `cpu`, `auto`, `vulkan`, `metal`, `cuda`, `rocm` |
