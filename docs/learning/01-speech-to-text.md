# Speech-to-text

> **Update (configurable models):** `--model` is now optional. Without it, Saylo uses `SAYLO_STT_MODEL` or the catalogue default installed by `voice-agent models download`, and the CPU unless `--backend`/`SAYLO_STT_BACKEND` says otherwise. The commands below are the ones that actually ran at the time. See [models and hardware](models-and-hardware.md).

## What We Built

Saylo has two speech-to-text commands. `transcribe` reads an existing WAV. `listen` captures one short utterance using the Linux desktop audio input. Both pass mono 16 kHz float32 samples to the same Parakeet function on CPU.

| Check | Evidence |
| --- | --- |
| WAV → transcript | A generated stereo 44.1 kHz WAV produced `Turn on the kitchen light`, including in the user's terminal. |
| Audio input → transcript | The same phrase played through a virtual PipeWire input produced the expected transcript. |
| Physical microphone → transcript | A five-second recording from the user's desktop terminal produced `Turn on the kitchen light` on CPU. |

## The Big Picture

```mermaid
flowchart LR
    WAV[WAV file] --> Decode[Decode and mix to mono]
    Decode --> PCM[16 kHz float32 PCM]
    PCM --> Model[Parakeet on CPU]
    GGUF[Cached GGUF weights] --> Model
    Model --> Text[Transcript on stdout]
```

## What Happens Step by Step?

1. The CLI checks the model path and opens the WAV.
2. SoundFile decodes the audio into a two-dimensional array. Each row is a moment in time, and each column is a channel.
3. Saylo averages the channels. SciPy resamples the mono signal to 16,000 samples per second when necessary.
4. The native runtime loads the GGUF and runs the model on the resulting one-dimensional array.
5. Saylo prints the transcript. The native runtime may also emit diagnostic messages on stderr.

## Important Concepts

**WAV and PCM.** Think of WAV as a package with a label that describes the audio inside. PCM is the sequence of measurements the decoder extracts. Float32 describes how each amplitude is stored.

**Channel count and sample rate.** Mono means one signal. A sample rate of 16 kHz means 16,000 amplitude measurements per second. Downmixing changes the number of channels. Resampling changes the number of measurements per second. Here, converting 44.1 kHz to 16 kHz uses the ratio 160/441.

**Weights and runtime.** GGUF is the file containing the model weights. The native runtime uses those weights to recognize speech. In the verified run it memory-mapped the existing cached file, so the CLI could reuse it in place.

## Understanding the Code

[`read_wav`](../../src/voice_agent/stt.py) handles the file format and audio preparation. [`transcribe_pcm`](../../src/voice_agent/stt.py) starts from already-prepared samples. It opens a model on the chosen compute backend (`backend`, which was fixed to `"cpu"` in this step and is now a setting that still defaults to `"cpu"`), opens a session, and returns `session.run(pcm).text`. The context managers release the session and model when the call exits. Keeping the file decoder separate lets the microphone step reuse the inference function with samples held in memory. [Binding documentation](https://pypi.org/project/transcribe-cpp/0.6.0/)

## Real Example

The CPU smoke test used a generated clip of “Turn on the kitchen light” at 44.1 kHz with two channels. This tested both conversion operations on the way to a real transcript. FFmpeg with the Flite filter was used only to make the test input. Run these commands from the repository root to put the clip in Saylo's ignored `tmp/` folder.

```bash
mkdir -p tmp
ffmpeg -hide_banner -loglevel error -y -f lavfi \
  -i "flite=text='Turn on the kitchen light.':voice=slt" \
  -ar 44100 -ac 2 tmp/saylo-step1.wav

MODEL_PATH="$(find "$HOME/.cache/huggingface/hub/models--handy-computer--parakeet-unified-en-0.6b-gguf/snapshots" \
  -name parakeet-unified-en-0.6b-Q8_0.gguf -print -quit)"
env -u TRANSCRIBE_LIBRARY uv run --offline --locked voice-agent \
  transcribe tmp/saylo-step1.wav --model "$MODEL_PATH"
```

The command exited successfully and stdout was `Turn on the kitchen light`. The runtime reported strict CPU mode. The offline command assumes a synced environment and a cached model. The two local pytest tests, including the stereo downmix and resample check, passed independently.

## What Could Go Wrong?

- A missing model path produces an error. Point the argument at the actual GGUF file.
- Empty or unreadable audio produces an error. Check that the input plays and is a WAV container.
- A runtime load error can indicate incompatible weights or a native library override. The tested path used the installed native package and left `TRANSCRIBE_LIBRARY` unset.

## What I Should Remember

- Parakeet receives a mono float32 array at 16 kHz.
- The decoder handles the WAV. The recognizer handles the PCM.
- A model path lets Saylo reuse compatible weights from the local cache.
- A generated speech clip verifies the real pipeline. It gives no measurement of microphone or room-noise performance.

## Check Your Understanding

1. What changes when a stereo recording is downmixed?
2. Why would changing a sample-rate label alone break the transcription input?
3. Which function can the microphone step reuse?

### Answer key

1. Two channel values at each instant become one value.
2. The PCM samples would still be spaced for the original rate. Interpreting them at the new rate changes the apparent duration and pitch.
3. `transcribe_pcm`, once microphone samples are prepared as mono 16 kHz float32 PCM.

## Step 2: Microphone to text

```text
Microphone → FFmpeg → mono 16 kHz float32 PCM in memory → transcribe_pcm() → text
```

The `listen` command records one fixed-duration utterance. On Linux, FFmpeg opens the PulseAudio input and converts the capture to the sample format Parakeet expects. Instead of writing a WAV, FFmpeg sends raw samples back through its output pipe. Saylo calls the same `transcribe_pcm()` function used in Step 1. The model never needs to know where the sound came from. [FFmpeg audio input documentation](https://ffmpeg.org/ffmpeg-devices.html#pulse)

Use the same `MODEL_PATH` from the WAV example. From your desktop terminal, start the command and say “Turn on the kitchen light” after the prompt.

```bash
uv run --locked voice-agent listen --seconds 5 --model "$MODEL_PATH"
```

The expected result is `Turn on the kitchen light` in the terminal. Saylo uses the default input. If you need another one, get its name with `pactl list short sources` and pass it with `--source`. Prefer a microphone input for a spoken test. A source ending in `.monitor` captures the output sent to the corresponding speaker or virtual sink.

**Virtual input check.** The local integration check played `tmp/saylo-step1.wav` into a temporary virtual PipeWire sink. Saylo ran `voice-agent listen --seconds 5 --source "$sink.monitor" --model "$MODEL_PATH"` and printed `Turn on the kitchen light` using the cached model on CPU. The virtual sink was removed after the check.

**Physical microphone check.** The user ran the five-second `listen` command above with the default desktop input and spoke “Turn on the kitchen light.” Saylo printed `Turn on the kitchen light`. The runtime reported `parakeet: using cpu backend (strict)`.

### Where the code lives

[`cli.py`](../../src/voice_agent/cli.py) reads the duration and source, shows the recording prompt, and prints the transcript. [`microphone.py`](../../src/voice_agent/microphone.py) opens the input through FFmpeg and turns its output bytes into a float32 array. [`stt.py`](../../src/voice_agent/stt.py) runs the same inference function for both input paths.

### Next milestone

The first Kokoro experiment will take a sentence, send it to the existing local HTTP server, and save the returned speech as a WAV under `tmp/`. The test will check that the file opens and contains the sentence. This verifies text-to-speech on its own before the two halves are connected.
