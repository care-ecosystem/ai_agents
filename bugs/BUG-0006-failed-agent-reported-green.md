# BUG-0006 · A failed agent produced a successful run, with no annotation

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was High** · **Found** 2026-12-24 ·
**Affects:** every dry run

## What happens

The run that died on `error_max_turns` ([BUG-0005](./BUG-0005-turn-budget-too-low.md))
reported:

```
✓ main Agent pipeline (self) · 51541248038
✓ resolve in 5s
✓ run / stage in 16s
```

Green. No annotation on the job. No comment on the issue. From the outside, indistinguishable
from a stage that ran perfectly and had nothing to say.

## Why

Two deliberate choices combined into a hole:

1. The agent step is `continue-on-error: true`, so a failed stage can still record itself
   and clean up.
2. `Verify the transition` — which turns a stage that did not move the label into
   `agent:failed` — is skipped when `dry_run` is true, because in dry run the label is
   *supposed* not to move.

So in dry run, nothing at all noticed that the agent had failed.

## Impact

Dry run is the mode `docs/roadmap.md` tells you to spend days in while tuning prompts. In
exactly that mode, a broken stage looked like a working one. Someone tuning a prompt would
have read "success", seen no comment, and had no idea why.

## How to see it

Set `max_turns: 1` for a stage and dispatch it in dry run. Before the fix: a green run.

## Resolution

A `Report the agent outcome` step fails the job whenever the agent step did not succeed,
in either mode, and names the likely causes:

```
##[error]The agent step did not succeed (outcome: failure).
##[error]Common causes: the turn budget for this stage is too low
##[error](look for 'error_max_turns' above and raise max_turns in config/stages.yml)...
```

`Verify the transition` and `Record the stage` are now `always()` so they still run when it
fails.
