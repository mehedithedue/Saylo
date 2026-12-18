# Cursor setup for Saylo

Cursor reads the shared instructions in [`../AGENTS.md`](../AGENTS.md) and the shared skills in [`../.agents/skills/`](../.agents/skills/), the same files every other agent uses. This folder holds only what is Cursor-specific:

| File | Role |
|------|------|
| `rules/learning-journey.mdc` | Always-on: one approved step at a time |
| `rules/python-scaffold.mdc` | Applies when editing `src/`, `tests/`, or `pyproject.toml` |

Saylo's skill commands (`/saylo-start-milestone`, `/saylo-test-step`, `/saylo-document-step`, `/saylo-check-progress`) and the mentor skill `saylo-voice-learning` live in `.agents/skills/`.
