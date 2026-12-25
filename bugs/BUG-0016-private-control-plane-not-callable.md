# BUG-0016 · A private control plane cannot be called by anything

**State:** 🟢 **FIXED** 2026-12-25 — verified by a run that reached the engine ·
**Severity: was Critical** · **Found** 2026-12-24 ·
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

## First fix, and why it was not enough

Setting the access level was done, and it is genuinely required:

```bash
gh api --method PUT repos/care-ecosystem/ai_agents/actions/permissions/access \
  -f access_level=organization
```

**The next run failed identically.** That fix was recorded as resolved before it was verified,
which was wrong — the evidence for it was that it was a plausible cause, not that it worked.

## The actual blocker

`care_radiology_test` is **public**. `ai_agents` is **private**. GitHub's reference page settles
it with a table, not prose:

| Caller repository | Accessible workflows repositories |
|---|---|
| `private` | `private` and `public` |
| **`public`** | **`public`** |

A public repository can call reusable workflows **only** from public repositories, and the
`access_level` setting does not change that — it only widens sharing among repositories that
could already see a private one.

Source: `docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations#access-to-reusable-workflows`

## Why this is architectural, not a test-repo quirk

**The real CARE repositories are public** — `care`, `care_fe`, and the `care_*` plugin fleet. So
a private control plane cannot serve any of them. This is not something the sandbox happened to
hide; it means the current architecture cannot do the job it was built for.

## The options, none of which I should pick alone

1. **Make `ai_agents` public.** The only path GitHub's docs affirm for a public caller. The
   prompts and rulesets become readable by anyone — they are judgment, not secrets, and the
   secrets stay secrets. Cheapest, and it works for every CARE repo.
2. **Govern only private repositories.** Works today with no change. Rules out the entire public
   CARE fleet, so it is not really an option for the stated goal.
3. **Replace the reusable-workflow call with `repository_dispatch`.** The target sends an event;
   the control plane runs the whole job and checks the public target out itself. No visibility
   restriction, and `care_radiology_test` already uses `peter-evans/repository-dispatch`
   elsewhere so there is precedent. A real redesign of the caller and the engine's trigger
   handling, and the docs do not discuss it as a remedy — this is our inference.
4. **Copy the engine into each target repo.** Always permitted, and it destroys the reason the
   control plane exists.

## Note on option 1

Both GitHub sharing pages carry a warning worth reading first: when a private repo's workflows
are used by other repositories, outside collaborators on those repositories can view the run
logs, gaining indirect visibility. Making the control plane public removes that asymmetry rather
than creating a new exposure — the logs were already partly visible.

## What this says about the sandbox

Three bugs now — [BUG-0015](./BUG-0015-control-plane-token-scoped-to-target.md), this one, and
arguably the CARE rules never being exercised — were undetectable while the only governed
repository was the control plane itself. A sandbox that *is* the thing under test is not a
sandbox.

The first run against a second repository found two criticals in ten minutes.


---

## What was done, 2026-12-25

**Option 1.** `care-ecosystem/ai_agents` is public, and the six stage prompts, `_shared/` and the
CARE rulesets moved to a private repository the engine checks out at run time
([1fa267d](../../commits/1fa267d)). The mechanism is public because it has to be; the judgment is
private because it can be.

```bash
$ gh api repos/care-ecosystem/ai_agents --jq .visibility
public
$ gh api repos/care-ecosystem/care_radiology_test --jq .visibility
public
```

The `access_level` step from the first fix is gone with it — GitHub rejects it outright on a
public repository (`Access policy only applies to internal and private repositories`), which is
the clearest possible confirmation that it was never the blocker.

## Verified, 2026-12-25

[Run 51774310370](https://github.com/care-ecosystem/care_radiology_test/actions/runs/51774310370),
fired by labelling `care_radiology_test#1` with `agent:ready`:

```
Set up job                               success     <- the engine resolved
Check credentials are present            failure
Split the target repository              skipped
Decide whether this run is publicly visible  skipped
... every remaining engine step           skipped
```

**That is the fix.** The symptom was zero seconds, no job, no log — GitHub refusing the
reference before parsing it. There is now a job, running `agent-stage.yml` from this repository,
listing all twenty-eight of its steps. A public caller reaches a public engine.

It fails at its own first gate, on missing secrets, which is
[BUG-0020](./BUG-0020-secrets-set-on-the-control-plane-only.md) and a different problem. An
earlier run the same day, 51749107801, failed identically — so the engine had in fact been
reachable since the split; what had not happened was anyone reading past the red cross.

What is still unverified is everything downstream of the preflight: the rules checkout across
accounts, and `compose_prompt.py` finding the prompts under `.rules/agent_pipeline/`. Those are
tracked where they belong — [BUG-0010](./BUG-0010-rules-token-wrong-installation.md) and
BUG-0020 — not here.

## What it cost to fix

A second defect, immediately: making the control plane public made every run's artifacts public
too, including the prompts the split had just made private.
See [BUG-0017](./BUG-0017-run-trace-publishes-the-private-prompts.md). A third followed from the
same change — [BUG-0019](./BUG-0019-split-switched-off-the-invariant-ci-enforces.md).
