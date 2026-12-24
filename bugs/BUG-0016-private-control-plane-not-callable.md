# BUG-0016 · A private control plane cannot be called by anything

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was Critical** · **Found** 2026-12-24 ·
**Affects:** every governed repository other than the control plane itself

## What happens

With the caller workflow merged, the App installed and the labels created, applying `agent:ready`
to `care-ecosystem/care_radiology_test#1` produced:

```
X main .github/workflows/agent-pipeline.yml · 51622721372
X This run likely failed because of a workflow file issue.
```

**Zero seconds.** No job, no log, no annotation — the same unreadable `startup_failure` shape as
[BUG-0001](./BUG-0001-caller-missing-id-token.md) and
[BUG-0002](./BUG-0002-required-secrets-kill-at-startup.md), from a third cause.

## Why

```
$ gh api repos/care-ecosystem/ai_agents --jq .private
true
$ gh api repos/care-ecosystem/ai_agents/actions/permissions/access --jq .access_level
none
```

`ai_agents` is private, and a private repository's reusable workflows are callable **only from
that repository** until its Actions access level is widened. The default is `none`.

So the caller in `care_radiology_test` referenced
`care-ecosystem/ai_agents/.github/workflows/agent-stage.yml@main` and GitHub refused before
parsing anything.

## Impact

**The entire control-plane architecture was unreachable.** Not "degraded" — no governed
repository other than `ai_agents` could run a single stage, and the failure produced nothing to
read.

Like [BUG-0015](./BUG-0015-control-plane-token-scoped-to-target.md), this was invisible for the
whole build because every run until today targeted `ai_agents`, where the workflow is local and
the restriction does not apply. Two critical bugs in one architecture, both hidden by the same
blind spot: **the sandbox was the control plane.**

## How to see it

```bash
gh api repos/care-ecosystem/ai_agents/actions/permissions/access --jq .access_level
```

`none` on a private control plane means no other repo can use it.

## Resolution

```bash
gh api --method PUT repos/care-ecosystem/ai_agents/actions/permissions/access \
  -f access_level=organization
```

`organization` lets any repository in `care-ecosystem` call the reusable workflow. The repo stays
private — this grants the ability to *call* a workflow, not to read the code. `docs/setup.md`
now carries it as a required step.

If the control plane were made public this would be unnecessary, which is one argument for doing
so; the counter-argument is that the prompts are the judgment and are worth keeping private.

## What this says about the sandbox

Three bugs now — [BUG-0015](./BUG-0015-control-plane-token-scoped-to-target.md), this one, and
arguably the CARE rules never being exercised — were undetectable while the only governed
repository was the control plane itself. A sandbox that *is* the thing under test is not a
sandbox.

The first run against a second repository found two criticals in ten minutes.
