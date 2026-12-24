# BUG-0003 · A patch claimed to add the credentials check and silently added nothing

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was Low** (process, not product) ·
**Found** 2026-12-24

## What happens

[BUG-0002](./BUG-0002-required-secrets-kill-at-startup.md) was fixed in two parts: make
the secrets optional, and add a step that checks them. The commit landed. The secrets were
optional. **The step was not there.**

The next run showed it:

```
✓ Set up job
✓ Split the target repository
X Mint the agent token
  ##[error][@octokit/auth-app] appId option is required
```

The intended first step, `Check credentials are present`, is absent — and the failure is an
opaque message from inside a third-party action, three steps in.

## Why

The edit was applied with a string replacement whose anchor text no longer existed, because
an earlier edit had rewritten that section. The replacement matched nothing, changed
nothing, and **reported nothing**. Only the second of the two replacements in that script
carried an assertion.

## Impact

A fix was believed to be in place and was not. Had the next run not happened to show the
step list, this would have been discovered much later — most likely by someone else hitting
the original confusing error and concluding the fix did not work.

## How to see it

```bash
python3 -c "import yaml;d=yaml.safe_load(open('.github/workflows/agent-stage.yml'));print([s['name'] for s in d['jobs']['stage']['steps'][:2]])"
```

Expected: `['Check credentials are present', 'Split the target repository']`

## Resolution

The step was added, with an assertion on the anchor. **Every** programmatic edit to this
repo now asserts that its anchor matched before writing.

**Verified** on run 51535762387: `Check credentials are present` runs first and fails with
the named error.
