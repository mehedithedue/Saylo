# Learning Notes

Short, plain-English notes on concepts learned while building `voice-agent-harness`.

- **Zero-copy model reuse:** Pointing `transcribe-cpp` at Handy's existing GGUF weights and `kokoro-reader` over HTTP avoids downloading duplicate gigabytes of models.
