# currentstatus/

**Where this is, right now, and what you should look at.** Start here.

Rewritten whenever something material changes. If the date below is stale, trust the
repository over this page and say so.

**As of 2026-12-25, 10:30 UTC.**

---

## What changed today

**The control plane is public and the prompts are not in it.** A public repository can only call
reusable workflows from public repositories, and `care`, `care_fe` and the whole `care_*` fleet
are public — so the engine had to be public, and the judgment had to move out of it. The six
prompts, `_shared/` and the CARE rulesets now live in a private rules repo named by the
`AGENT_RULES_REPO` **secret** and checked out at run time. Mechanism public, judgment private:
the split `care_ci` already uses.

**It cost three defects, all found the same day, all the same blind spot** — moving files out of
a repository, and making it public, does more than move files:

- [BUG-0017](../bugs/BUG-0017-run-trace-publishes-the-private-prompts.md) — every run uploaded
  the composed prompt as an artifact, and artifacts follow the repository's read access. The
  prompts the split had just made private were being published to a public repository, 18KB at a
  time. **Thirteen such artifacts are public right now.** Fixed in the engine; the thirteen are a
  decision, below.
- [BUG-0018](../bugs/BUG-0018-rules-repo-named-in-a-public-repo.md) — the private repo was named
  in a bug file and in a hard-coded path. Fixed.

- [BUG-0019](../bugs/BUG-0019-split-switched-off-the-invariant-ci-enforces.md) — **CI had been
  red on `main` since the split and nobody looked.** The validator ran its per-stage checks only
  when the prompts were present, so in CI — which has no checkout of the private repo — the
  write-tool invariant was not being checked at all. A `Write` grant to any analysis stage would
  have merged green. Restored; invariant 2 still cannot be checked in CI.

**The engine is reachable, and one step is in the way.**
[BUG-0016](../bugs/BUG-0016-private-control-plane-not-callable.md) is **closed** — labelling
`care_radiology_test#1` produced a real job running `agent-stage.yml` from this repository, where
before there was no job at all. It then died on its own first step:

```
##[error]Missing secret(s): AGENT_APP_ID AGENT_APP_PRIVATE_KEY CLAUDE_CODE_OAUTH_TOKEN
```

The secrets were set on `ai_agents`, and a called workflow inherits the **caller's** secrets, not
those of the repository it is defined in — so no governed repo but the control plane can run a
stage. That is [BUG-0020](../bugs/BUG-0020-secrets-set-on-the-control-plane-only.md), it is the
only thing in the way, and **it needs whoever holds the App's private key** (see "What to do
next"). Everything past the preflight — the rules checkout across accounts, the prompts being
found under `.rules/agent_pipeline/` — is still unexercised.

## In one paragraph

**Stages 1, 2 and 3 now run and produce output worth reading.** Four more bugs found and fixed
in this pass, three of them the same shape. Stages 4, 5 and 6 have still never run, and stage 4
is the one that writes code.

**The agents now read the CARE rules.** Confirmed on run 51561748210:
`::notice::CARE rules loaded: .rules/care_all_skills/references/product-owner.md`, and stage 1's
output changed because of it — it now names which rung of the cheapest-yes ladder it landed on,
which is the step that makes the role worth having and which it previously skipped entirely.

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

## What is not done

- **The CARE rules have not been tested on CARE work.** See the caveat below — this matters more
  than it sounds.
- **Stage 1 still leaks implementation detail** into its acceptance criteria.
- **Stages 5 and 6 have never produced output.**
- **No prompt has been tuned.** Roadmap phase 3 — the bulk of the remaining work.
- **No agent has written code.** Stages 4–6 have never run.
- **Nothing is evaluated.** The golden sets in each `SPEC.md` do not exist; every quality
  claim in them is a target, not a result.
- **The seven negative tests have not been run.** Do not point this at a real repository
  until they pass — [testing.md](../docs/testing.md#tier-4--the-full-chain).

## Open bugs

**Three.** One 🔴 open and blocking, two 🟡 workarounds. Full list: [bugs/](../bugs/README.md).

| | | |
|---|---|---|
| [BUG-0020](../bugs/BUG-0020-secrets-set-on-the-control-plane-only.md) | The four secrets exist only on `ai_agents` | **Blocking.** Needs the App private key, which GitHub will not give back — regenerate it if the local copy was deleted. Four `gh secret set --org … --visibility all` commands |
| [BUG-0017](../bugs/BUG-0017-run-trace-publishes-the-private-prompts.md) | The run trace published the private prompts | Fixed in the engine. **Thirteen artifacts are still public** — deleting them is irreversible and they are the only record of those runs |
| [BUG-0019](../bugs/BUG-0019-split-switched-off-the-invariant-ci-enforces.md) | The validator stopped enforcing invariant 1 in CI | Restored and verified against a checkout-less copy. **Invariant 2 cannot be checked in CI** while the prompts are private — `guard.py` is what actually holds the gate |

Fifteen others found and closed. The shape below is still the one to watch for.

**Four of them share one shape**, and it is the thing to watch for from here:
[BUG-0009](../bugs/BUG-0009-contract-told-stages-to-write-files.md),
[BUG-0011](../bugs/BUG-0011-ladder-had-no-heading-to-live-under.md),
[BUG-0012](../bugs/BUG-0012-prescribed-checklist-silently-replaced.md) and the stage-3 repeat —
**the agent produces something plausible instead of the thing it was asked for, and the output
looks complete either way.** Stage 2 wrote a full seven-row stress table containing none of the
seven prescribed rows. Stage 1 dropped the cheapest-yes ladder entirely. None was visible by
reading the output on its own merits; each needed the output compared against the instruction,
line by line.

That comparison is what the `SPEC.md` quality gates are for, and it is the part of tuning that
cannot be delegated or skipped.

## What stage 2 and 3 produce now

**Stage 2** — all seven prescribed stress rows, each `n/a` with a reason where it does not apply,
plus four domain-specific rows added below them. `Unknowns` present.

**Stage 3** — audits stage 2, verifies two stress rows against the code, and writes a plain
"For the human" section that names a concrete risk and what to look at. **It did not apply the
human gate**, which is the invariant that matters most.

Both still need tuning against their `SPEC.md` gates on more than one issue before they are
trusted.

## Before and after the rulesets

Both runs are on issue #2, stage 1, Haiku. Marked against `agent_pipeline/1-product-owner/SPEC.md`
§7, in the private rules repo.

| Gate | Before | After |
|---|---|---|
| All seven headings | ✅ | ✅ (plus a Context section naming what documentation it found) |
| **Names the cheapest-yes rung** | ❌ absent | ✅ "Rung 4 — new code. Rungs 1–3 ruled out…" |
| Instance-level vs facility-level | ❌ absent | ➖ correctly judged not applicable, and said why |
| No implementation detail | ❌ | ❌ still names `gh label edit` in the criteria |
| Cost / turns | $0.08, 11 turns | $0.18, 17 turns — it reads three rule files now |

**The caveat that matters more than the table.** `ai_agents` is not a CARE repo, and the agent
worked that out for itself: *"`.rules/` exists but contains CARE-specific guidance not applicable
here (this is infrastructure code, not clinical)."* That is the right call — instance-vs-facility
scoping is meaningless for a shell script — and it is good judgment rather than a miss.

But it means **this run proves the plumbing, not the rules.** Whether the CARE rulesets improve
CARE work is still unmeasured, and a sandbox issue in a control-plane repo cannot measure it. The
real test is an issue in `care` or a `care_*` plugin.

## The first real output, assessed

[Issue #2's comment](https://github.com/care-ecosystem/ai_agents/issues/2), marked against
`agent_pipeline/1-product-owner/SPEC.md` §7:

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

### 1. The six agent prompts — `agent_pipeline/*/PROMPT.md`, in the private rules repo

**This is the judgment, and it is the part most likely to be wrong in a way no test
catches.** Everything else is plumbing, and it is no longer in this repository — that is the
point of the split. Read at least `1-product-owner/PROMPT.md` and `4-senior-dev/PROMPT.md` — the
first shapes everything downstream, the second is the only one that writes code.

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

[bugs/](../bugs/README.md) — seventeen defects in two days, nearly all in the plumbing rather
than the agents. Worth skimming for whether the class of mistake concerns you. The three from
today ([0016](../bugs/BUG-0016-private-control-plane-not-callable.md),
[0017](../bugs/BUG-0017-run-trace-publishes-the-private-prompts.md),
[0018](../bugs/BUG-0018-rules-repo-named-in-a-public-repo.md)) are one story: **the sandbox was
the control plane, so nothing about serving a second repository was ever exercised.**

---

## What to do next

**0. Set the four secrets at the organisation.** Nothing else can happen first — see
[BUG-0020](../bugs/BUG-0020-secrets-set-on-the-control-plane-only.md). `--visibility all`
matters: the CARE fleet is public and the default does not reach it. If the App's private key
was deleted locally as step 2 of setup.md instructs, generate a fresh one on the App's settings
page; it invalidates the old key, not the installation.

**0b. Then re-fire the dry run.** Remove and re-apply `agent:ready` on
`care-ecosystem/care_radiology_test#1` — re-applying a label that is already there raises no
event. About `$0.15`, writes nothing, and it exercises the two things still unproven: the rules
checkout across accounts, and the prompts being found under `.rules/agent_pipeline/`.

*(The thirteen public artifacts holding the prompts were downloaded and deleted on 2026-12-25.
The copies are outside this repository, in `ai_agents_private_run_traces/` beside it.)*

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
