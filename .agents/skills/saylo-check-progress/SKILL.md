---
name: saylo-check-progress
description: >-
  Audit Saylo progress against the real repository. Use when the user runs
  /saylo-check-progress, asks what is done, what is next, or whether docs match code.
disable-model-invocation: true
---

# Check Saylo progress

Compare the tracker to the repository. Trust files over stale prose when they disagree.

## Read

1. `docs/learning/progress.md`
2. `AGENTS.md`
3. `README.md`
4. Application source under `src/voice_agent/`
5. `tests/`
6. Existing files under `docs/learning/`
7. `git status` and recent commits if useful

## Report

1. Current step and status
2. What exists in code vs what the tracker claims
3. Missing closeout (untested code, missing learning doc, stale README)
4. Machine notes that look wrong (venv, packages, model path, Kokoro port)
5. The single next action: explain, implement (only if already approved), test, or document

## Rules

- Never skip an unchecked step
- Never recommend starting a later `PLAN.md` phase because it looks impressive
- Do not edit application code in this mode unless the user separately approved that work
