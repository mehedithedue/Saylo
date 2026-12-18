# Text-to-speech with Kokoro

> **Update (configurable settings):** the server and voice can now come from `SAYLO_TTS_URL` and `SAYLO_TTS_VOICE` as well as `--server` / `--voice`. See [setup](../setup.md).

## What We Built

`voice-agent speak` turns a typed sentence into a WAV. Saylo calls the existing Kokoro HTTP server, which runs the speech model.

## The Big Picture

```text
Typed sentence → HTTP request → Kokoro Lite on CPU → raw PCM → playable WAV
```

## What Happens Step by Step?

1. Saylo takes the text, server URL, voice, and output path from the CLI.
2. It posts JSON to `/v1/audio/speech` and asks Kokoro for a complete PCM response.
3. Kokoro synthesizes the requested voice. The response contains 24,000 mono samples per second, each stored as a signed 16-bit little-endian number.
4. Saylo checks that the response has the expected media type and contains complete samples. It writes the samples into a WAV with the sample rate, channel count, and width in its header.

## Important Concepts

**HTTP client and server.** Saylo sends the text and receives audio bytes. Kokoro owns model loading and speech generation. You can change where Kokoro runs by changing the server URL.

**PCM and WAV.** PCM contains the measurements of the sound. Think of the WAV header as instructions attached to those measurements. A player needs those instructions to know how fast to play the samples and how many channels they represent. Kokoro's 24 kHz output is independent of the 16 kHz input we used for Parakeet.

## Understanding the Code

[`cli.py`](../../src/voice_agent/cli.py) defines the `speak` command. [`tts.py`](../../src/voice_agent/tts.py) handles the request and uses Python's `wave` module to write the WAV. Keeping the function in its own module also lets other parts of Saylo call it later. [Kokoro server guide](https://github.com/mehedithedue/read-me-kokoro/blob/main/docs/server-guide.md)

## Real Example

The verification used the existing Kokoro Lite 2.0.0 server code and cached FP32 ONNX weights. A temporary server ran on loopback port 18880. Its health response reported `engine: lite` and `device: cpu`, and the voice endpoint listed `af_heart` among 54 voices.

```bash
uv run --offline --locked voice-agent speak "The kitchen light is on." \
  --server http://127.0.0.1:18880 --output tmp/saylo-speech.wav

ffprobe -v error -select_streams a:0 \
  -show_entries stream=sample_rate,channels,codec_name,duration \
  -of compact tmp/saylo-speech.wav
```

Saylo printed `Wrote tmp/saylo-speech.wav`. FFprobe reported one channel, 24 kHz, signed 16-bit PCM, and a duration of 1.95 seconds. Running the existing Parakeet CLI on the WAV produced `The kitchen light is on.` The temporary server was then stopped. For a regular Kokoro server on port 8880, omit `--server`. The default output is `tmp/saylo-speech.wav`.

## What Could Go Wrong?

- If Saylo reports a connection error, check that Kokoro is running and that the server URL reaches its `/health` endpoint.
- If Kokoro returns an HTTP error for a voice, check the voice ID against `/v1/audio/voices`.
- The default filename is reused on subsequent runs. Pass `--output` to keep multiple clips.

## What I Should Remember

- Saylo sends text and Kokoro generates audio.
- The output format is mono 24 kHz, signed 16-bit PCM inside a WAV.
- FFprobe checks the file format. The Parakeet round trip checks that the expected words were recognizable.

## Check Your Understanding

1. Which process runs the Kokoro model?
2. Why does Saylo write a WAV header?
3. What does Parakeet verify in the round-trip check?

### Answer key

1. The Kokoro server process.
2. The header describes how a player should interpret the PCM bytes.
3. It checks that the generated audio contains the expected words.

## Next Step

Add a text-only LLM command with a configurable provider. Test one typed question and one text reply before linking the LLM to either audio path.
