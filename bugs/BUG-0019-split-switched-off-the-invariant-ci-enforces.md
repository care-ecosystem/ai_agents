# BUG-0019 · The split switched off the invariant CI says it enforces

**State:** 🟡 **WORKAROUND** 2026-12-25 — invariant 1 restored, invariant 2 still uncheckable in
CI · **Severity: High** · **Found** 2026-12-25 ·
**Affects:** every change to `config/stages.yml` since the prompts moved

## What happens

CI has been **red on `main` since the split**, and nobody looked:

```
$ gh run list --repo care-ecosystem/ai_agents --workflow validate.yml --limit 2
completed  failure  Split mechanism from judgment so the engine can be public  51748997380
completed  success  Reopen BUG-0016: the access-level fix did not work         51623617213
```

```
  FAIL  CI rejects a write tool on an analysis stage (it was accepted, and should not be)
  FAIL  CI rejects docs drifting from config (it was accepted, and should not be)
23 passed, 2 failed
```

Read that failure carefully. It is not "the validator broke". It is **the validator accepted a
stage-1 `Write` grant** — the self-test deliberately injects one and demands a refusal, and in CI
no refusal came.

`CLAUDE.md` states as invariant 1: *"Only `4-senior-dev` may hold a write tool. Granting `Write`
or `Edit` to any other stage fails `scripts/validate.py`."* In CI, it did not.

## Why

`scripts/validate.py` ran its per-stage checks in one loop that began:

```python
for key, s in stages.items():
    if PROMPTS is None:
        continue
```

The loop contained the prompt checks **and** the two invariants **and** the `target:` check
**and** the collection of `all_labels` that the `docs/labels.md` drift check reads. The prompts
moved to a private repository; CI has no token for it and so no checkout; `PROMPTS` is `None`;
the loop body never executed.

So in CI the tool-permission invariant was not checked, and `docs/labels.md` was only checked
against the three control labels rather than all twelve — which is the second failure.

Locally it all passed, because a local clone of the rules repo is on disk. **The check was alive
exactly where someone was already looking and dead exactly where nobody was.**

## Impact

The security boundary of the design is "only stage ④ may write, enforced in CI, not by asking a
model to behave". For every commit since the split, that enforcement was a local convention. A
change granting `Write` to stage ①, ②, ③, ⑤ or ⑥ would have merged green.

Nothing exploited it — no stage config changed in that window — so the damage is to the claim,
not to any run. The claim is load-bearing: it is the stated reason the pipeline is six agents
rather than one.

## How to see it

Run the validator somewhere with no rules checkout and no `CARE_RULES_PATH`, after adding
`Write` to a stage's `tools` in `config/stages.yml`. Before the fix: exit 0.

## Fix

`scripts/validate.py` now splits the loop. Everything derivable from `config/stages.yml` alone —
the write-tool invariant, the `target:` check, and the label collection — runs unconditionally.
Only the checks that must read `PROMPT.md` and `SPEC.md` are skipped when there is no checkout,
and the note says which.

Verified against a copy of the repo with no rules checkout in reach: clean exit 0, and exit 1
with `1-product-owner: granted write tools ['Write'] but only ['4-senior-dev'] may write code`
when a write tool is injected.

## What is still open

**Invariant 2 cannot be checked in CI.** "No prompt may apply `agent:approved-to-build`" is a
grep over files CI cannot see, and giving public CI a token to the private repo to fix that would
undo the split. What stands in for it:

- `scripts/selftest.sh` checks it locally, where the clone exists, and the negative test
  for it passes there;
- `scripts/guard.py` reads the issue timeline before stage ④ and refuses to build if a bot
  applied the label — which is the control that actually matters, since the other two are a
  prompt and a grep and this one survives a model that ignores both.

The real fix is for the **rules repository to run this validator against itself** on its own
push, with the config fetched from here. Not built.

## What this says

The split was tested by running the self-test — which passed, locally, for the same reason the
bug existed. **A test that reads a file the environment may not have is two tests, and only one
of them was ever run.** The CI result was sitting on `main` for the whole working day,
distinguishable from green only by looking.
