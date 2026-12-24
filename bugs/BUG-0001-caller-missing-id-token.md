# BUG-0001 · Callers did not grant `id-token: write`, so every run died at startup

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was Critical** · **Found** 2026-12-24 ·
**Affects:** every stage, every repository · **Fix:** commit adding `id-token: write` to both callers

## What happens

Label an issue, or dispatch a stage by hand. The run appears and dies instantly:

```
completed  startup_failure  Label sync is all-or-nothing  Agent pipeline (self)  issues  1s
```

`gh run view` says only:

```
X This run likely failed because of a workflow file issue.
```

There is **no job, no step, no log and no annotation**. `gh api .../jobs` returns an empty
list. The check-suite has no check-runs. There is nothing at all to read.

## Why

A called workflow's `GITHUB_TOKEN` permissions are capped by its caller's. The engine's job
asks for:

```yaml
permissions:
  contents: read
  id-token: write      # the Claude action's GitHub App authentication needs it
```

Both callers granted `contents`, `issues` and `pull-requests` — and not `id-token`. Asking
for more than the caller granted is rejected before the run starts.

`actionlint` does not catch this and cannot: each file is individually valid. The defect is
in the *relationship* between two files.

## Impact

**The pipeline could not run at all.** Not one stage, ever — and the failure mode gave a
reader nothing to go on. Two hypotheses were investigated and discarded first (missing
secrets, the `inputs` context on a non-dispatch event) before the cause was found by
elimination: a `workflow_dispatch` run failed identically to a label-triggered one, which
ruled out anything event-specific.

## How to see it

```bash
python3 scripts/check_permissions.py
```

With the grant removed:

```
  FAIL  install/caller-workflow.yml: 'id-token' is 'unset' but the engine's job
        requests 'write' -- the run will fail at startup
```

## Resolution

`id-token: write` added to `.github/workflows/pipeline.yml` and
`install/caller-workflow.yml`, with a comment saying why.

`scripts/check_permissions.py` compares every caller against the engine's job and is wired
into `scripts/selftest.sh`, so narrowing the grant now fails CI rather than producing an
unreadable run.

**Verified:** the next run reached `Mint the agent token` and failed there on a missing
secret instead — a real job, with a real log.
