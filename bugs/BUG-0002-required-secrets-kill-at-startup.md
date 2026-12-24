# BUG-0002 · A missing secret killed the run at startup, with nothing to read

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was Medium** · **Found** 2026-12-24 ·
**Affects:** any repository where setup is incomplete

## What happens

Before the secrets were configured, every run ended as `startup_failure` with no job and no
log — the same unreadable symptom as [BUG-0001](./BUG-0001-caller-missing-id-token.md),
from a different cause, which is what made that one take so long to find.

## Why

The engine declared its secrets as required:

```yaml
    secrets:
      CLAUDE_CODE_OAUTH_TOKEN:
        required: true
```

With `secrets: inherit`, GitHub checks required secrets *before* the run begins. A missing
one aborts it with no diagnostics at all.

## Impact

The most likely state for a new installation — setup not finished — produced the least
diagnosable failure GitHub can produce. `docs/runbook.md` promised that a
misconfiguration would name itself. It did the opposite.

## How to see it

Remove a secret and dispatch a stage. Before the fix: `startup_failure`, nothing to read.
After: a named error in the first step.

## Resolution

All three secrets declared `required: false`, with a `Check credentials are present` step
that names exactly which are missing and points at `docs/setup.md`:

```
##[error]Missing secret(s): AGENT_APP_ID AGENT_APP_PRIVATE_KEY CLAUDE_CODE_OAUTH_TOKEN
```

**Verified** on run 51535762387, which failed at that step with that message.

`docs/runbook.md` now lists bare `startup_failure` as cause 0, with what to check.
