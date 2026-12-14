# Learning Notes

Short, plain-English notes on concepts learned while building Saylo.

The step-by-step story lives in `docs/learning/`. This file keeps one sentence per new concept. The checklist of what is done is `docs/learning/progress.md`.

- **Zero-copy model reuse:** Pointing `transcribe-cpp` at Handy's existing GGUF weights and `kokoro-reader` over HTTP avoids downloading duplicate gigabytes of models.
