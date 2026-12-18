---
name: saylo-test-step
description: >-
  Run and report real tests for the current Saylo learning step. Use when the
  user runs /saylo-test-step, asks to verify a milestone, or wants proof that the
  current step works.
disable-model-invocation: true
---

# Test the current Saylo step

This command runs Step C of the learning cycle. It does not implement new features.

## Read first

1. `.agents/skills/saylo-voice-learning/SKILL.md`
2. `docs/learning/progress.md`
3. The source and tests for the current unchecked step

## What to run

1. Always run unit tests that cover pure logic: `uv run python -m pytest`
2. For Milestone 1 Step 1, also run the real WAV → Parakeet command once the CLI exists
3. Label each result as unit test or real-model / microphone check
4. Do not claim success unless the command actually ran in this session

## Report format

Show:

- Exact command
- Input (file path, phrase, or fixture)
- Output (stdout or key lines)
- Pass / fail against the expected behavior
- Limits (CPU-only, missing model, Kokoro down, etc.)

If you cannot run a check, say exactly what the user should run and what they should see.

## Stop

Do not start the next step. Do not write the learning doc unless the user also asks for `/saylo-document-step` or closeout.
