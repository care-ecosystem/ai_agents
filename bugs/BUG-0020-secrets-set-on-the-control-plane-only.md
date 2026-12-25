# BUG-0020 · The secrets were set on the control plane, which is the one repo that does not need them

**State:** 🔴 **OPEN** 2026-12-25 — needs the key holder · **Severity: High** · **Found** 2026-12-25 ·
**Affects:** every governed repository except the control plane

## What happens

With [BUG-0016](./BUG-0016-private-control-plane-not-callable.md) fixed, the first run that
actually reached the engine died at its own first step:

```
##[error]Missing secret(s): AGENT_APP_ID AGENT_APP_PRIVATE_KEY CLAUDE_CODE_OAUTH_TOKEN
```

[Run 51774310370](https://github.com/care-ecosystem/care_radiology_test/actions/runs/51774310370),
and identically [51749107801](https://github.com/care-ecosystem/care_radiology_test/actions/runs/51749107801)
three hours earlier.

## Why

`docs/setup.md` said to set them like this, and that is what was done:

```bash
gh secret set AGENT_APP_ID --repo care-ecosystem/ai_agents --body "…"
```

A secret on `ai_agents` belongs to `ai_agents`. The caller passes `secrets: inherit`, which
forwards **what the caller can see** — and `care_radiology_test` can see none of them. A called
workflow does not inherit the secrets of the repository it is defined in; it never has.

Same blind spot as [BUG-0015](./BUG-0015-control-plane-token-scoped-to-target.md) and BUG-0016,
for the third time: while the only governed repository was the control plane, a secret on the
control plane looked like a secret everywhere.

## Impact

**No repository other than the control plane can run a single stage.** The pipeline reaches the
engine and stops one step later. It is the last thing between here and a first real run.

## How to see it

```bash
gh secret list --org care-ecosystem
gh secret list --repo care-ecosystem/care_radiology_test
```

Neither lists `AGENT_APP_ID`, `AGENT_APP_PRIVATE_KEY`, `CLAUDE_CODE_OAUTH_TOKEN` or
`AGENT_RULES_REPO`.

## Fix

Set all four at the organisation, visible to public repositories — `care`, `care_fe` and the
`care_*` fleet are all public, and the default visibility does not reach them:

```bash
gh secret set AGENT_APP_ID            --org care-ecosystem --visibility all --body "<app id>"
gh secret set AGENT_APP_PRIVATE_KEY   --org care-ecosystem --visibility all < <key.pem>
gh secret set CLAUDE_CODE_OAUTH_TOKEN --org care-ecosystem --visibility all
gh secret set AGENT_RULES_REPO        --org care-ecosystem --visibility all --body "<owner/repo>"
```

**This needs the key holder.** The App's private key is not readable back out of GitHub, and
`docs/setup.md` tells you to delete the local copy after setting it — so if that was followed,
generate a fresh private key on the App's settings page. Generating a new one does not
invalidate the installation; it invalidates the old key only.

`docs/setup.md` step 2 was corrected the same day to say organisation-wide, with the visibility
flag and the reason.

## What this says

Three defects now from one assumption. The control plane was the sandbox, so **every per-repo
thing — a token's scope, a workflow's visibility, a secret's owner — was tested in the one
configuration where it could not fail.** The first run against a second repository has now found
all three.
