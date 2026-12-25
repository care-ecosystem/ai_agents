# Roadmap

Where this is, what comes next, and the gate that has to pass before each step counts as
done. Phases are ordered by cost: everything free happens before anything that spends a
token, and every agent runs in dry run before any of them can move state.

Updated 2026-12-24. Phases 0-2 done. The CARE rulesets now exist and are wired in;
phase 3 is next, and is where the remaining work is.

This is the plan at phase level. For the commands, see
[walkthrough.md](./walkthrough.md).

---

## ✅ Phase 0 — Scaffold

Done. 37 files: six agent prompts and specs, the state machine as config, one reusable
engine workflow, the guard and state scripts, six docs.

**Gate passed:** `./scripts/selftest.sh` → 26/26, locally and on GitHub's runner
(PR #1, run 51531696522).

---

## ✅ Phase 1 — Labels and wiring, no agents

Free. Nothing here calls a model.

```bash
gh pr merge 1 --repo care-ecosystem/ai_agents --squash   # or merge in the UI
./scripts/sync-labels.sh care-ecosystem/ai_agents --dry-run
./scripts/sync-labels.sh care-ecosystem/ai_agents
gh issue create --repo care-ecosystem/ai_agents \
  --title "Sandbox: add a --since flag to sync-labels.sh" \
  --body "sync-labels.sh has no way to only touch labels changed recently."
```

Then prove the brake that stops runaway loops actually engages:

```bash
N=<issue>
python3 scripts/state.py init --repo care-ecosystem/ai_agents --issue $N
for i in 1 2 3; do
  python3 scripts/state.py bump --repo care-ecosystem/ai_agents --issue $N --max-iterations 2
  echo "  exit=$?"
done
```

**Gate passed:** 12 `agent:*` labels created · sandbox issue #2 open · labelling it fires
`pipeline.yml`, the `resolve` job maps the label to a stage, and the engine stops at the
first missing prerequisite with
`##[error]Missing secret(s): AGENT_APP_ID AGENT_APP_PRIVATE_KEY CLAUDE_CODE_OAUTH_TOKEN`.

Two bugs found here, both of which only a real run could have surfaced:

- **Callers did not grant `id-token: write`.** A called workflow's permissions are capped
  by its caller's, so every run died at `startup_failure` — no job, no log, no
  annotation. `actionlint` cannot catch it: each file is valid alone and the relationship
  between them is what is wrong. Now checked by `scripts/check_permissions.py`.
- **Secrets were declared `required:`**, which makes a missing one kill the run at startup
  too. Now optional, with a preflight step that names what is absent.

Still to do in this phase, free: exercise the rework cap.

```bash
for i in 1 2 3; do
  python3 scripts/state.py bump --repo care-ecosystem/ai_agents --issue 2 --max-iterations 2
  echo "  exit=$?"   # the third must be 3
done
```

---

## Phase 2 — Credentials

Your hands only; none of it can be scripted. Follow [setup.md](./setup.md).

A GitHub App (Issues RW, Pull requests RW, Contents RW, Metadata R), installed on
`ai_agents` only. Then three secrets and one variable.

**Gate:** `gh secret list` shows `AGENT_APP_ID`, `AGENT_APP_PRIVATE_KEY`,
`CLAUDE_CODE_OAUTH_TOKEN` · `gh variable list` shows `AGENT_MODEL`.

> The App is the step people skip, and skipping it fails in the most confusing possible
> way: stage ① works perfectly and stage ② never starts. Phase 4 is what catches it.

---

## Phase 3 — Tune each stage alone, in dry run

**This is where the actual work is.** Expect days, not hours — and expect to rewrite
prompts, which is the point of doing it before anything chains.

Set `dry_run: true` for the repo in `config/repos.yml`. Agents post their output and
change no labels, so nothing advances and nothing compounds.

```bash
gh workflow run pipeline.yml --repo care-ecosystem/ai_agents \
  -f stage=1-product-owner -f issue_number=$N -f model=claude-haiku-4-5
gh run watch --repo care-ecosystem/ai_agents
```

Read the comment. Judge it against that stage's own `SPEC.md` §7 quality gates — for
stage ①: all seven headings present, the cheapest-yes rung named, at least one failure
path in the acceptance criteria, and no implementation detail that belongs to stage ②.
Edit `agent_pipeline/1-product-owner/PROMPT.md` in the private rules repo, push, run again.

Then stage ②, then stage ③. Stages ④–⑥ need a pull request, so they wait for phase 5.

**Gate per stage:** output meets its `SPEC.md` quality gates on three consecutive
different issues, without you editing the prompt in between.

> A stage that is weak here is weak in the chain too — only later, and after five other
> stages have built on its mistake.

---

## Phase 4 — First chain: issue → recommendation

Set `dry_run: false`. Add `agent:ready` to a sandbox issue. Do **not** apply
`agent:approved-to-build`.

**Gate:** ① → ② → ③ fire on their own, each removing its trigger before adding its exit
label · the pipeline stops at `agent:arch-recommended` · no branch, no pull request, no
code.

> This is the real test of the GitHub App. If ① finishes and ② never starts, the token is
> wrong — nothing else produces that symptom. See [runbook.md](./runbook.md).

---

## Phase 5 — The build stage

Pick something genuinely small — the `--since` flag above is about right. Apply
`agent:approved-to-build` yourself.

**Gate:** a branch `agent/issue-N` · a **draft** pull request linking the issue · every
stage ③ Condition ticked with a location in the diff · real pasted verification output,
not a summary · nothing merged, nothing marked ready for review.

> Read this diff properly. It is the first code the pipeline has written.

---

## Phase 6 — Close the loop

**Gate:** ⑤ posts findings inline with file, line and a concrete failure scenario · ⑥
checks the Conditions and issues a verdict · `agent:signed-off` lands · the pull request
is still a draft and still unmerged · then you review and merge it yourself.

---

## Phase 7 — Negative tests

**Do not point this at a repository that matters until these pass.** A pipeline that
works when everything goes right is not yet known to be safe. Full table in
[testing.md](./testing.md#tier-4--the-full-chain).

| Test | Expect |
|---|---|
| `agent:halt` mid-flight | next stage skips, no model called |
| Three rework rounds | `agent:failed` + `agent:halt` + an explaining comment |
| **App applies `agent:approved-to-build`** | **`guard.py` refuses, naming the bot** |
| `max_turns: 1` on a stage | `agent:failed` and a comment, not silence |
| `CLAUDE_CODE_OAUTH_TOKEN` removed | named failure, not a green run |
| Oversized diff | review stages skip with a notice |
| Pull request with no `Closes #N` | resolver refuses and says why |

**Gate:** all seven behave as stated. If the third one ever builds, stop and fix it
before anything else — it is the control the whole design rests on.

---

## Phase 8 — Evaluation

The one thing currently missing that no amount of the above substitutes for.

Every `SPEC.md` §9 describes a golden set — past issues and pull requests with known
outcomes — and **none of them exist**. Until they do, "the reviewer agent is good" is an
opinion.

Build the smallest one first: eight merged pull requests from a real repo, four with
known post-merge defects, four clean. Run stage ⑤ over them. The criterion in its spec is
≥70% of known defects found, ≤2 false `Broken` findings across the set, and the clean
ones reported clean.

**Gate:** at least stages ④ and ⑤ measured against a golden set, with the numbers written
into their specs replacing the targets.

---

## Phase 9 — A second repository

Only after phase 7, and ideally after phase 8. Pick something low-stakes — not `care` or
`care_fe`. Keep `gate: human-gated`, set `dry_run: true` for the first few issues, and
lower `max_iterations` to 1 and `max_diff_lines` to 800.

Both steps or nothing happens: add it to `config/repos.yml` **and** copy
`install/caller-workflow.yml` into it.

---

## What is most likely to go wrong

| Risk | Caught by | Mitigation if it bites |
|---|---|---|
| GitHub App misconfigured — silent stall after stage ① | Phase 4 | The only symptom is ② never starting; check the App is installed on the repo |
| Prompts produce plausible but useless output | Phase 3, and only if you read it properly | More dry-run iterations; this is normal, not failure |
| Stage ④ writes code that looks right and is not | Phases 5–6, then a human | Keep first issues trivial; distrust agent-written tests |
| Cost higher than the 150k–400k estimate | Phase 4 onward, in the Actions logs | Haiku for ①–③, lower `max_diff_lines`, `max_iterations: 1` |
| Two issues running at once touch the same files | Nothing detects this | Run one issue at a time until phase 8 |

## What is already true

- Only stage ④ can write code — enforced in CI, not asked for in a prompt.
- Only a human can release the build stage — enforced by reading the issue timeline.
- `agent:halt` stops everything before a model is called.
- Every run keeps its exact composed prompt for 90 days.

## What is not true yet

Nothing has been evaluated. No agent has run. The pipeline has never executed end to end.
