# The pipeline

```
 a human opens an issue and adds agent:ready
         │
         ▼
  ① product owner ─────────────────────────────── agent:spec-ready
    What is the problem, who is affected, what
    would done look like? Runs the cheapest-yes
    ladder first: can this be answered without
    new code at all?
         │
         ▼
  ② architect ──────────────────────────────────── agent:options-ready
    Three genuinely different approaches —
    minimal, moderate, most suitable — each with
    what it forecloses, and all three stressed
    against the same seven adversarial cases.
         │
         ▼
  ③ senior architect ──┬─────────────────────────── agent:arch-recommended
    Audits the three,  │                             ⏸ waits for a human
    verifies two of    │
    the stress rows    └─────────────────────────── agent:needs-clarity
    against real code,                               ⏸ waits for a human
    recommends one with Conditions attached.
    Recommends. Does not decide.
         │
         │   a human reads it and adds agent:approved-to-build
         ▼
  ④ senior developer ───────────────────────────── draft PR + agent:in-review
    Builds on agent/issue-N, matching the
    surrounding code. Runs the repo's own tests
    and pastes the real output. Draft only.
         │
         ▼
  ⑤ developer review ───────────────────────────── agent:dev-reviewed
    Correctness, legibility, proportionality.
    Findings inline, on the line, each with a
    concrete failure scenario.
         │
         ▼
  ⑥ architect review ──┬────────────────────────── agent:signed-off
    Did it build what  │                            ⏸ a human merges
    was approved? What │
    does it cost us?   └────────────────────────── agent:changes-requested
                                                    back to ④, iteration++
```

Stop at any point with `agent:halt`.

## Where it stops on its own

Three places, by design:

- **`agent:arch-recommended`** — the design is ready and a person decides whether to
  spend a build on it.
- **`agent:needs-clarity`** — stage ③ found a question only a person can answer.
- **`agent:signed-off`** — the pull request is open and reviewed by agents. A person merges.

And one place by exhaustion: the rework cap, which applies `agent:failed`.

## What each stage may touch

| Stage | Reads | Writes | Can it change code? |
|---|---|---|---|
| ① product owner | issue, repo | issue comment, labels | **no** |
| ② architect | issue, repo, prior decisions | issue comment, labels | **no** |
| ③ senior architect | issue, repo, prior decisions | issue comment, labels | **no** |
| ④ senior developer | issue, repo, full history | branch, draft PR, labels | **yes** — the only one |
| ⑤ developer review | diff, full tree | inline + summary comments, labels | **no** |
| ⑥ architect review | diff, Conditions, stage ⑤ | summary comment, labels | **no** |

Enforced in `config/stages.yml` and checked by `scripts/validate.py`, which fails CI if
any stage but ④ is granted a write tool.

## How a run is put together

1. A label event in the target repo hits its caller workflow.
2. The caller resolves the label to a stage and finds the issue holding the state.
3. It calls `agent-stage.yml` in this repo.
4. The engine mints a GitHub App token, checks out this repo for the prompts and the
   target repo for the code, and resolves the stage's settings from `config/`.
5. `scripts/guard.py` decides whether to run at all — halt, failure, the human gate,
   the rework cap, the diff size.
6. `scripts/compose_prompt.py` assembles `_shared/contract.md` + `_shared/context.md` +
   the stage's `PROMPT.md`.
7. `anthropics/claude-code-action@v1` runs it.
8. `scripts/verify_transition.py` checks a label actually moved, and sets `agent:failed`
   if not — a stalled pipeline looks identical to a working one otherwise.
9. The composed prompt and the guard's decision are kept as a run artifact for 90 days.

## The brakes

| Brake | Where |
|---|---|
| `agent:halt` kill switch | `scripts/guard.py`, before any model call |
| Rework cap | `scripts/state.py` + `guard.py` |
| One run per issue | `concurrency` in `agent-stage.yml` |
| Turn and time budgets | `config/stages.yml` |
| Diff size gate | `guard.py`, stages ⑤ and ⑥ |
| Tool allowlist per stage | `config/stages.yml`, enforced in CI |
| Human gate verified on the timeline | `guard.py` |
| `dry_run` | `config/repos.yml` |
