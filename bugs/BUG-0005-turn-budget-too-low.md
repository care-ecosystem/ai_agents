# BUG-0005 · Stage 1 died at turn 16 of 15, before posting anything

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was High** · **Found** 2026-12-24 ·
**Affects:** stage 1 observed; every stage by implication

## What happens

```json
{ "type": "result", "subtype": "error_max_turns", "is_error": true,
  "duration_ms": 62028, "num_turns": 16 }
```

```
##[error]Execution failed: Reached maximum number of turns (15)
```

The agent spent its whole budget establishing context and was cut off before writing
anything.

## Why

The budgets in `config/stages.yml` were chosen by judgment and never measured —
`docs/design-notes.md` said so under "known gaps". Stage 1 had `max_turns: 15`.

The shared context primer asks every stage to read the issue and its comments, `CLAUDE.md`,
`README.md`, `CONTRIBUTING.md`, the decisions directories, and to grep for an existing
pattern — before a word of output. That is most of 15 turns on its own.

## Impact

A run that costs money and produces nothing. Worse, it was **reported as success** — see
[BUG-0006](./BUG-0006-failed-agent-reported-green.md).

## How to see it

```bash
gh run view <id> --repo care-ecosystem/ai_agents --log | grep -E '"subtype"|"num_turns"'
```

`"subtype": "error_max_turns"` is the signature.

## Resolution

Raised across all six stages: 1 → 30, 2 and 3 → 40, 4 → 90, 5 and 6 → 45.

`max_turns` is a ceiling, not a target. Raising it costs nothing unless it is used, and
`timeout_minutes` still bounds a runaway.

**Verified:** the next stage-1 run completed in **11 turns**, `"subtype": "success"`,
$0.08 — comfortably inside the new budget and, usefully, inside the old one too once the
agent was not thrashing.
