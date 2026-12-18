---
name: saylo-start-milestone
description: >-
  Start the next Saylo learning step. Reads the progress tracker, explains
  that step, and stops before code. Use when the user runs /saylo-start-milestone
  or asks to start the next Saylo milestone.
disable-model-invocation: true
---

# Start the next Saylo milestone

This command prepares the next Saylo learning step. It does not implement it.

## Read first

Read these files before proposing anything:

1. `AGENTS.md`
2. `.agents/skills/saylo-voice-learning/SKILL.md`
3. `docs/learning/progress.md`

Then inspect the repository. List application source, tests, and learning docs. Check `git status`. Trust the files over the tracker's prose when they disagree, and say so.

## Decide the next action

Walk the checklist in `docs/learning/progress.md` from the top.

- If the current step has code but was not tested, or the learning doc or tracker was not updated, the next action is closeout for that step only. Run the missing test, write only that step's learning doc, update the tracker and README status, then stop and ask before the following step.
- If the current step is not started, or it was explained and the user has not approved code in this conversation, explain and stop.
- If the user has already approved the current step in this conversation, say that approval is already in hand and implement only that step using the saylo-voice-learning skill. Do not start the following step.

Never skip an unchecked step. Never open a later milestone because it seems useful.

## Explain and stop

When the next action is explanation, cover:

- What are we building?
- Why do we need it?
- How does it work?
- What are the main pieces?
- What will happen when we run it?

Add one simple diagram, one realistic example, and the smallest implementation you would make. Name the files you expect to touch.

Then stop. Do not create or edit application code, tests, or learning docs in this mode.

## Closeout check

Before calling a step done, confirm all of these:

- The behavior ran, with the command, input, and output recorded.
- The matching file under `docs/learning/` describes that run, not a generic tutorial.
- `docs/learning/progress.md` matches the repo.
- README states the current step and how to run what works.
- The user has been asked whether to continue, and the next step has not been started.
