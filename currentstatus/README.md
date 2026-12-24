# currentstatus/

**Where this is, right now, and what you should look at.** Start here.

Rewritten whenever something material changes. If the date below is stale, trust the
repository over this page and say so.

**As of 2026-12-24, 09:05 UTC.**

---

## In one paragraph

**The agents now have CARE rules — but they have not read them yet.** The consolidated per-role
rulesets are written and the pipeline is wired to load them; two manual steps stand between here
and proving it changed anything. Before this, `grep -ci care` across all six stage prompts
returned 0 six times.

**Stage 1 works end to end.** It read issue #2, wrote a requirement under all seven
required headings, and posted it as a dry-run comment without moving any label — run
51543965494, about `$0.15`. No bugs are open. What remains is the part that takes time and
judgment: the output has two clear quality-gate failures, stages 2–6 have never produced
anything, and nothing has been evaluated. No agent has written a line of code.

## What is done

| | |
|---|---|
| Scaffold | 6 agent prompts + specs, state machine as config, one reusable engine, 8 docs |
| Self-test | **28 checks, green** locally and in CI |
| CARE rulesets | Written — `principles.md` 61→236 lines, a new `design-reviewer.md`, four rewritten roles |
| Pipeline wiring | Each stage mapped to its ruleset; engine warns if the checkout is missing |
| Setup | GitHub App `care-agents` (App ID 6374971) installed on `care-ecosystem/ai_agents`, 3 secrets, `AGENT_MODEL` |
| Labels | 12 `agent:*` labels created |
| Sandbox | Issue [#2](https://github.com/care-ecosystem/ai_agents/issues/2) "Label sync is all-or-nothing" |
| **Stage 1, working** | Posted a requirement to issue [#2](https://github.com/care-ecosystem/ai_agents/issues/2) — seven headings, dry-run prefixed, no labels moved |

## Blocked on you — two manual steps

Neither can be scripted, and nothing downstream works until both are done.

1. **Merge [my_skills PR #1](https://github.com/jagankumar-egov/my_skills/pull/1).** The pipeline
   reads `rules_ref: main`, so the rulesets have to be there.
2. **Install the `care-agents` App on `jagankumar-egov/my_skills`** —
   https://github.com/settings/apps/care-agents/installations → add that repository. Contents:
   read is enough. Without it the rules checkout 404s, the engine warns, and every stage silently
   falls back to its generic prompt.

Then the verification below is a single command.

## What is not done

- **The rules have never reached a model.** Written, wired, unproven.
- **Stage 1's output does not yet pass its own quality gates.** Two failures, below.
- **Stages 2–6 have never produced output.** Only stage 1 has run.
- **No prompt has been tuned.** Roadmap phase 3 — the bulk of the remaining work.
- **No agent has written code.** Stages 4–6 have never run.
- **Nothing is evaluated.** The golden sets in each `SPEC.md` do not exist; every quality
  claim in them is a target, not a result.
- **The seven negative tests have not been run.** Do not point this at a real repository
  until they pass — [testing.md](../docs/testing.md#tier-4--the-full-chain).

## Open bugs

**None.** Nine found and closed today, all in the plumbing rather than the agents. Full
list and the convention: [bugs/](../bugs/README.md).

## The first real output, assessed

[Issue #2's comment](https://github.com/care-ecosystem/ai_agents/issues/2), marked against
`agents/1-product-owner/SPEC.md` §7:

| Gate | |
|---|---|
| All seven headings present | ✅ |
| Posted as a comment, `DRY RUN` prefixed, no labels moved | ✅ |
| Acceptance criteria include a failure path | ⚠️ one, thin — "handles gracefully if `gh label view` returns unexpected output" |
| **Names which rung of the cheapest-yes ladder it landed on** | ❌ **not stated at all** |
| **No implementation detail** | ❌ acceptance criteria 1 and 2 name `gh label edit` — that is stage 2's job |

Two clear failures. Both are prompt problems, not model problems: the cheapest-yes ladder
is step 1 of the prompt and the agent skipped straight past it, and the boundary against
implementation detail is stated in the Boundaries section at the end, where it is easy to
lose. **This is exactly what phase 3 is for** — the first tuning pass should make step 1's
output mandatory in the comment and move the no-implementation rule next to the
acceptance-criteria heading.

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

**1. Do the two manual steps above.**

**2. Re-run stage 1 and compare against the existing comment on issue #2.** This is the whole
test of whether the ruleset work achieved anything — the previous run failed exactly two gates,
and both are things the rules now state explicitly:

- does it name which rung of the cheapest-yes ladder it landed on?
- does it say instance-level or facility-level?

Check the run log first for `::notice::CARE rules loaded:`. If it says `::warning::No rules at`
instead, step 2 above is not done and the comparison is meaningless.

```bash
gh workflow run pipeline.yml --repo care-ecosystem/ai_agents \
  -f stage=1-product-owner -f issue_number=2 -f model=claude-haiku-4-5
```

About `$0.15` a run. Repeat until the output passes on three different issues with no
edits in between.

**3. Then stage 2**, which has never run. It needs stage 1's comment on the issue, which
now exists — so it can be dispatched directly.

Full plan: [roadmap.md](../docs/roadmap.md) phase 3.

---

## Money

| | |
|---|---|
| Spent so far | about `$0.55` across six agent runs, most of it on failures |
| A stage-1 run on Haiku | `$0.08` clean, `$0.18` when it thrashed on denied tools |
| A full six-stage pass, estimated | 150k–400k tokens — **arithmetic, not observation** |

`dry_run: true` is on for this repo. Agents post but change no labels, so nothing chains.

---

## Honest assessment

The plumbing is in reasonable shape and is now defended by tests that have each been
watched to fail. Eight bugs in a day is not alarming for this kind of work — all were in
the harness, several were only findable by running it, and each left a test behind.

There is now one data point on the thing that matters: stage 1's output is **structurally
correct and substantively mediocre**. It followed the format and skipped the step that
makes the stage worth having — asking whether the thing needs building at all. That is a
fixable prompt problem and a fair result for a first run on Haiku, but it is one data
point on one sandbox issue, and it should not be read as more. Treat any claim about agent
quality — including the success criteria written into the specs — as a target until a
golden set says otherwise.

The riskiest remaining step is stage 4, which writes code. It has never run.

---

## Map

| Question | File |
|---|---|
| What is wrong in care-learnings? | [care-learnings-defects.md](./care-learnings-defects.md) |
| How do I set this up and run it? | [docs/walkthrough.md](../docs/walkthrough.md) |
| What is the plan? | [docs/roadmap.md](../docs/roadmap.md) |
| How do I test a change? | [docs/testing.md](../docs/testing.md) |
| It broke | [docs/runbook.md](../docs/runbook.md) |
| What does this label mean? | [docs/labels.md](../docs/labels.md) |
| Why is it built this way? | [docs/design-notes.md](../docs/design-notes.md) |
| What is broken? | [bugs/](../bugs/README.md) |
