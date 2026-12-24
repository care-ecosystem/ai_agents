# currentstatus/

**Where this is, right now, and what you should look at.** Start here.

Rewritten whenever something material changes. If the date below is stale, trust the
repository over this page and say so.

**As of 2026-12-24, 08:30 UTC.**

---

## In one paragraph

The control plane is built, on `main`, and CI is green. The GitHub App, secrets and labels
are configured, and a real agent has run end to end against a real issue — it cost eight
cents and took 11 turns. **It has not yet produced usable output**: the one open bug is
that a stage can finish cleanly and publish nothing. Detection for that is now in the
engine; the fix that should stop it happening is written but unverified. Nothing has been
evaluated for quality, and no agent has written a line of code.

## What is done

| | |
|---|---|
| Scaffold | 6 agent prompts + specs, state machine as config, one reusable engine, 8 docs |
| Self-test | **27 checks, green** locally and in CI |
| Setup | GitHub App `care-agents` (App ID 6374971) installed on `care-ecosystem/ai_agents`, 3 secrets, `AGENT_MODEL` |
| Labels | 12 `agent:*` labels created |
| Sandbox | Issue [#2](https://github.com/care-ecosystem/ai_agents/issues/2) "Label sync is all-or-nothing" |
| First agent run | Reached the model, 11 turns, `$0.08`, `subtype: success` |

## What is not done

- **No stage has produced output a person can read.** See [BUG-0008](../bugs/BUG-0008-agent-output-discarded.md).
- **No prompt has been tuned.** Roadmap phase 3 — the bulk of the remaining work.
- **No agent has written code.** Stages 4–6 have never run.
- **Nothing is evaluated.** The golden sets in each `SPEC.md` do not exist; every quality
  claim in them is a target, not a result.
- **The seven negative tests have not been run.** Do not point this at a real repository
  until they pass — [testing.md](../docs/testing.md#tier-4--the-full-chain).

## Open bugs

| | | Severity |
|---|---|---|
| [BUG-0008](../bugs/BUG-0008-agent-output-discarded.md) | A stage can finish clean and publish nothing | 🔴 High |

Seven closed today. Full list and the convention: [bugs/](../bugs/README.md).

---

## What you should review

In this order. The first two are worth your time; the rest can wait.

### 1. The six agent prompts — `agents/*/PROMPT.md`

**This is the judgment, and it is the part most likely to be wrong in a way no test
catches.** Everything else is plumbing. Read at least
[`1-product-owner`](../agents/1-product-owner/PROMPT.md) and
[`4-senior-dev`](../agents/4-senior-dev/PROMPT.md) — the first shapes everything
downstream, the second is the only one that writes code.

Ask of each: would a competent person given only this produce what you want? Is anything
in it ambiguous enough to be read two ways?

### 2. `docs/design-notes.md` — the deviations

Three things here depart from standards you already hold, and each says so:

- **`care_agents` says "judgment stays with the human".** This automates three of five
  judgment steps. The table in that doc is the honest accounting — tell me if the line is
  in the wrong place.
- **The intake step was skipped.** That process says INTAKE → ANALYSIS → CATALOG → SPEC →
  BUILD and is at step 1. This went straight to BUILD.
- **This sits at level 5 on the `AI_Learnings` autonomy ladder**, whose rule is "climb only
  when forced".

### 3. `config/stages.yml` — the budgets and tool grants

Turn budgets were guessed, then raised once after a real failure. Tool allowlists per stage
are the security boundary: only stage 4 may write, enforced in CI. Worth a look at whether
stage 4's grant is narrow enough for your taste.

### 4. The bug files

[bugs/](../bugs/README.md) — eight defects in one day, all in the plumbing rather than the
agents. Worth skimming for whether the class of mistake concerns you.

---

## What to do next

**Now, free:** nothing outstanding.

**Next, costs ~$0.10:** re-run stage 1 and see whether it posts.

```bash
gh workflow run pipeline.yml --repo care-ecosystem/ai_agents \
  -f stage=1-product-owner -f issue_number=2 -f model=claude-haiku-4-5
gh run watch --repo care-ecosystem/ai_agents
gh issue view 2 --repo care-ecosystem/ai_agents --comments
```

A comment prefixed `**DRY RUN**` means BUG-0008's fix holds and phase 3 can start. No
comment means the job now fails loudly instead of lying, and the prompt needs more work.

**Then:** [roadmap.md](../docs/roadmap.md) phase 3 — tune stages 1, 2 and 3 in dry run
until each meets its own `SPEC.md` quality gates on three different issues.

---

## Money

| | |
|---|---|
| Spent so far | about `$0.25` across four agent runs |
| A stage-1 run on Haiku | `$0.08` |
| A full six-stage pass, estimated | 150k–400k tokens — **arithmetic, not observation** |

`dry_run: true` is on for this repo. Agents post but change no labels, so nothing chains.

---

## Honest assessment

The plumbing is in reasonable shape and is now defended by tests that have each been
watched to fail. Eight bugs in a day is not alarming for this kind of work — all were in
the harness, several were only findable by running it, and each left a test behind.

What is not yet known is the thing that matters: **whether these agents produce work worth
reading.** No evidence either way exists. The first stage-1 output will be the first data
point, and one data point on a sandbox issue is not much. Treat any claim about agent
quality — including the success criteria written into the specs — as a target until a
golden set says otherwise.

The riskiest remaining step is stage 4, which writes code. It has never run.

---

## Map

| Question | File |
|---|---|
| How do I set this up and run it? | [docs/walkthrough.md](../docs/walkthrough.md) |
| What is the plan? | [docs/roadmap.md](../docs/roadmap.md) |
| How do I test a change? | [docs/testing.md](../docs/testing.md) |
| It broke | [docs/runbook.md](../docs/runbook.md) |
| What does this label mean? | [docs/labels.md](../docs/labels.md) |
| Why is it built this way? | [docs/design-notes.md](../docs/design-notes.md) |
| What is broken? | [bugs/](../bugs/README.md) |
