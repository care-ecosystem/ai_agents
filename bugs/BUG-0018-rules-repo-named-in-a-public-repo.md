# BUG-0018 · The private rules repository is named in the public control plane

**State:** 🟢 **FIXED** 2026-12-25 · **Severity: Low** · **Found** 2026-12-25 ·
**Affects:** the reason `AGENT_RULES_REPO` is a secret

## What happens

`AGENT_RULES_REPO` was made a **secret** rather than an Actions variable for one stated reason:
variables are printed into logs verbatim, and this repository's logs are public, so the private
repository's name should not be published.

Two files in this repository published it anyway:

```
bugs/BUG-0010-rules-token-wrong-installation.md:28   `<account>/<repo>`, is a *different account*
scripts/rules_path.py:20                             pathlib.Path.home() / "Office/Work/.../<repo>"
```

Both were written while this repository was private, and both became public with it on
2026-12-25. A third was nearly added the same day, in the course of writing up
[BUG-0016](./BUG-0016-private-control-plane-not-callable.md).

## Impact

Small and real. The name is not a credential — knowing it grants nothing, and the repository
stays private — but it is the one thing the secret was meant to withhold, so the control is
decorative while these lines exist. It also names an exact target to try the App's token against,
and `rules_path.py` published a personal filesystem layout along with it.

The more useful signal is the near-miss: **the third mention was about to be written by someone
who had just argued for the secret.** The convention is not self-enforcing.

## How to see it

```bash
grep -rn "<the rules repo's name>" --include="*.md" --include="*.py" --include="*.yml" .
```

## Fix

- `bugs/BUG-0010` now says "under a different account from the target" and links here.
- `scripts/rules_path.py` looks for a sibling directory containing `agent_pipeline/` instead of a
  hard-coded path. `CARE_RULES_PATH` still overrides it for a clone kept elsewhere. Verified: it
  resolves to the same checkout it did before.

Nothing enforces this. A `validate.py` check cannot grep for a name the repository is not allowed
to contain, which is the awkward shape of this class of problem — the test would have to carry
the secret. What is left is the rule, written down here: **never name the rules repository in
this repository, in a file or in a path.**
