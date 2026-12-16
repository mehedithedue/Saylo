# Learning Notes

Short, plain-English notes on concepts learned while building Saylo.

The step-by-step story lives in `docs/learning/`. This file keeps one sentence per new concept. The checklist of what is done is `docs/learning/progress.md`.

- **Model reuse:** Saylo can point `transcribe-cpp` at the existing Parakeet GGUF, and the native runtime can map its weights directly from that file.
- **PCM:** PCM samples represent the amplitude of the sound at regular intervals.
- **Downmixing:** Averaging a WAV's channels produces the single channel Parakeet expects.
- **Resampling:** Converting 44.1 kHz audio to 16 kHz changes the number of samples while preserving the clip's playback duration.
