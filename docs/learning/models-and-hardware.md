# Models and hardware: making Saylo run anywhere

## What We Built

Saylo no longer assumes one person's computer. The speech-to-text model, the compute hardware, the TTS server, and the LLM all come from **settings**, and each has a default that works out of the box:

- `voice-agent models download` installs the recommended speech-to-text model after showing its size, source, and license.
- `voice-agent models list` shows what Saylo knows about and what is installed.
- `--model` / `SAYLO_STT_MODEL` accepts a catalogue ID **or** a path to your own model file.
- `--backend` / `SAYLO_STT_BACKEND` chooses CPU (default), `auto`, or a specific GPU backend.
- `SAYLO_TTS_URL` / `SAYLO_TTS_VOICE` choose the TTS server and voice.

## The Big Picture

```text
                       ┌─ catalogue ID ─► model_catalog.toml ─► Hugging Face cache ─┐
--model / SAYLO_STT_MODEL ┤                                                            ├─► model file ─► transcribe-cpp ─► text
                       └─ file path ──────────────────────────────────────────────────┘        ▲
                                                               --backend / SAYLO_STT_BACKEND ─┘ (cpu by default)
```

## What Happens Step by Step?

1. You run `voice-agent transcribe recording.wav` with no `--model`.
2. `resolve_stt_model()` finds no flag and no `SAYLO_STT_MODEL`, so it uses the catalogue default, `parakeet-unified-en-0.6b`.
3. It asks the Hugging Face cache, with **no network call**, whether the pinned file is there. If not, it stops with: *Run: voice-agent models download parakeet-unified-en-0.6b*.
4. `stt_backend()` picks `cpu`, since nothing else was requested.
5. `transcribe-cpp` opens the file, reads from its metadata that it is a Parakeet model, and transcribes.

## Important Concepts

**Model file vs. engine vs. backend.** The *model file* is the learned weights, numbers stored on disk. The *engine* (`transcribe-cpp`) is the program that knows how to run those numbers. The *backend* is the hardware doing the arithmetic: CPU, or a GPU through Vulkan, Metal, CUDA, or ROCm. *Analogy:* a recipe (model), a cook (engine), and a kitchen (backend). The same recipe can be cooked in a small kitchen or a big one.

**GGUF.** A single-file format for model weights plus metadata such as "this is a Parakeet model" or "this is Whisper". Because the family is recorded inside the file, one engine can load many families. We checked: `transcribe-cpp` reports `arch = parakeet` from the file alone. That is why Whisper can be added later without new code.

**Quantization (the `Q8_0` in the filename).** The original weights are 32-bit floats. `Q8_0` stores them in about 8 bits each, so the file is roughly a quarter of the size and faster on a CPU, with almost the same accuracy. The model card reports a word error rate of 1.60% for Q8_0 vs 1.59% for full precision on LibriSpeech. *Analogy:* a high-quality JPEG of a huge photo. You can barely see the difference, and it's much smaller.

**Why CPU is the default.** Every computer has a CPU. GPUs differ by vendor and driver (NVIDIA CUDA, AMD ROCm, Apple Metal, Vulkan), and a broken driver can crash a program. So `cpu` is the safe default and `auto` is an opt-in. We tested `auto` with the GPU driver hidden: it fell back to the CPU and still transcribed correctly.

**The shared Hugging Face cache.** Many AI apps download models through the same library into the same folder. Saylo asks for an exact **revision** (a commit hash), so the cache can recognize a file it already has. A file that Handy downloaded is reused, not downloaded twice. After downloading, Saylo compares the file's **SHA-256** fingerprint with the catalogue, so a corrupted or tampered file is rejected.

**A catalogue, not a guess.** Saylo lists only models it has tested, with pinned revisions and hashes copied from the model's page. "It's a `.gguf`, so it probably works" is not good enough, because the file extension doesn't prove which model it is.

## Understanding the Code

[`model_catalog.toml`](../../src/voice_agent/model_catalog.toml) is data, not code, so adding a model is a reviewable data change:

```toml
default_stt = "parakeet-unified-en-0.6b"

[stt."parakeet-unified-en-0.6b"]
runtime = "transcribe-cpp"
repo_id = "handy-computer/parakeet-unified-en-0.6b-gguf"
filename = "parakeet-unified-en-0.6b-Q8_0.gguf"
revision = "843b1b175ace04f5a89d379c79e2518c0d065b25"
sha256 = "4b50b6dd…f38795"
```

(The ID is quoted because a bare `.` in a TOML key splits it into nested tables. The first run failed exactly that way, and a test now guards the catalogue.)

[`models.py`](../../src/voice_agent/models.py) resolves the setting:

```python
value = value or os.environ.get("SAYLO_STT_MODEL") or default_id
if value in catalog:
    path = cached_path(model)          # try_to_load_from_cache: no network
    if path is None:
        raise RuntimeError(f"... Run: voice-agent models download {value}")
    return SttModel(path, model.runtime)
path = Path(value).expanduser()        # otherwise: the user's own file, used in place
```

[`stt.py`](../../src/voice_agent/stt.py) turns a missing GPU backend into advice instead of `backend error (status 8)`:

```python
except BackendError as error:
    raise RuntimeError(f"The {backend!r} compute backend is not available on this computer. "
                       "Use --backend cpu (works everywhere) or --backend auto.") from error
```

## Real Example

```bash
uv run --locked voice-agent models list
```
```text
parakeet-unified-en-0.6b (default)
  Parakeet Unified English 0.6B (Q8_0); languages: en
  downloaded: …/huggingface/hub/models--handy-computer--parakeet-unified-en-0.6b-gguf/snapshots/843b1b17…/parakeet-unified-en-0.6b-Q8_0.gguf
```

`voice-agent models download` printed `Already downloaded: …`. The file already in the cache matched the pinned revision, and its SHA-256 matched the catalogue (`4b50b6dd…`).

| Command | Output |
|---|---|
| `voice-agent transcribe tmp/audit-speech.wav` (no `--model`) | `The kitchen light is on.` |
| same with `--model /path/to/file.gguf` | `The kitchen light is on.` |
| `SAYLO_STT_BACKEND=auto …` | `parakeet: using vulkan backend` → `The kitchen light is on.` |
| `auto` with the GPU driver hidden | `The kitchen light is on.` (CPU fallback) |
| `--backend vulkan` with the GPU driver hidden | `voice-agent: The 'vulkan' compute backend is not available on this computer. Use --backend cpu …` |
| `--model nope` | `voice-agent: Unknown model 'nope'. Use a path to a model file or one of: parakeet-unified-en-0.6b` |

The WAV was generated by Kokoro saying "The kitchen light is on." Tests: `22 passed`, all offline.

## What Could Go Wrong?

- **"not downloaded yet"**: run the printed `models download` command, or point `--model` at a file you already have.
- **A custom model doesn't load**: `transcribe-cpp` must support that model family. Check its [model list](https://github.com/handy-computer/transcribe.cpp).
- **Slow on an old laptop**: try a smaller model. Whisper base.en is 81 MiB and Parakeet TDT-CTC 110M is 129 MiB. They aren't in the catalogue until tested, but they work by path.
- **GPU errors**: go back to `cpu`. It always works.
- **Unusual names are misheard**: while checking these docs, Kokoro said "Saylo runs on any computer." and Parakeet wrote `Salo runs on any computer`. Speech models favour words they saw often in training, so product names and rare names can come out wrong. Milestone 4 should expect the LLM to see occasional mis-transcriptions.
- **Downloading on a metered connection**: `models download` asks first and shows the size.

## What I Should Remember

- Model, engine, and backend are three separate choices.
- GGUF files describe their own model family, so one engine can run Parakeet, Whisper, and more.
- CPU is the default because it works everywhere. A GPU is an opt-in speed-up.
- Downloads are explicit, pinned to a revision, hash-checked, and shared through the Hugging Face cache.
- Settings precedence: CLI flag > environment variable > default.

## Check Your Understanding

1. What has to change to support Whisper base.en?
2. Why does Saylo pin a `revision` and check `sha256`?
3. Why isn't `auto` the default backend?

### Answer key

1. Test the file with `--model /path/to/file`, then add one catalogue entry. No code changes, because `transcribe-cpp` already loads Whisper GGUFs.
2. The revision makes downloads reproducible and lets the shared cache reuse an identical file. The hash proves the file wasn't corrupted or swapped.
3. GPU drivers vary and can fail. CPU works on every machine, so it's the safe default, and `auto` is one setting away.

## Next Step

Milestone 4 joins the parts into one spoken turn: microphone → STT → LLM → sentence splitter → TTS → speaker. It reads the same settings, so it works with whichever models you chose.
