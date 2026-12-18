---
name: saylo-document-step
description: >-
  Write or update the Saylo learning document for a step that already ran.
  Use when the user runs /saylo-document-step, asks for the milestone writeup, or
  wants closeout docs after a successful test.
disable-model-invocation: true
---

# Document the current Saylo step

This command runs Step D of the learning cycle. Only document behavior that was tested.

## Read first

1. `.agents/skills/saylo-voice-learning/SKILL.md`
2. `docs/learning/progress.md`
3. The files and commands used in the tested step

## Rules

- Create or update only the learning doc for the step that just ran
- Do not invent tutorial content for unbuilt milestones
- Use real command, input, and output from the test run
- After Step 1, write `docs/learning/01-speech-to-text.md` for Step 1 only
- After Step 2, extend that same file; do not create later numbered docs early
- Write `docs/learning/00-project-overview.md` when the first tested step needs the project map, not before

## Required sections

1. What We Built
2. The Big Picture (one diagram)
3. What Happens Step by Step?
4. Important Concepts
5. Understanding the Code
6. Real Example
7. What Could Go Wrong?
8. What I Should Remember (3–7)
9. Check Your Understanding (3 questions + separate answer key)
10. Next Step (explain only, do not implement)

## Also update

- `docs/learning/progress.md` checklist and status
- README current-scope and run instructions
- One plain sentence in `docs/learning-notes.md` per new concept

## Stop

Summarize what changed, show the run command, and ask whether to continue. Do not start the next step.
