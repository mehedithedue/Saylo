# Cursor setup for Saylo

This folder is part of the learning and showcase surface: how the project teaches an agent to work in small, testable steps.

## Always-on

| File | Role |
|------|------|
| `rules/learning-journey.mdc` | One approved step at a time |
| `rules/python-scaffold.mdc` | Small Python changes when editing app/tests |

## Skills (slash commands)

| Command | Skill | When to use |
|---------|-------|-------------|
| `/start-milestone` | `skills/start-milestone` | Explain the next step, then stop |
| `/test-step` | `skills/test-step` | Run and report real verification |
| `/document-step` | `skills/document-step` | Write learning docs after a successful run |
| `/check-progress` | `skills/check-progress` | Audit tracker vs repository |

## Auto-invoked mentor skill

`skills/voice-learning` loads when the agent is explaining, implementing, testing, or documenting a milestone. It owns the explain → implement → test → document cycle.

Root instructions for any agent: `../AGENTS.md`. Architecture reference (later): `../PLAN.md`. What to build now: `../docs/learning/progress.md`.
