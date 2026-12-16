# Speech-to-text

## What We Built

Milestone 1, Step 1 turns an existing WAV file into text with Parakeet on CPU. The command takes paths to the recording and the model.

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

[`read_wav`](../../src/voice_agent/stt.py) handles the file format and audio preparation. [`transcribe_pcm`](../../src/voice_agent/stt.py) starts from already-prepared samples. It opens a model with `backend="cpu"`, opens a session, and returns `session.run(pcm).text`. The context managers release the session and model when the call exits. Keeping the file decoder separate lets the microphone step reuse the inference function with samples held in memory. [Binding documentation](https://pypi.org/project/transcribe-cpp/0.6.0/)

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

## Next Step

Capture one microphone utterance and pass its samples to the same transcriber. That will let us verify device capture separately from model inference.
