# Testing

Four tiers. Each costs more than the last, so work up them — most mistakes are
caught in tier 1, which is free and takes two seconds.

---

## Tier 1 — local, free, no GitHub

```bash
pip install pyyaml
./scripts/selftest.sh
```

26 checks: the state machine is internally consistent, every stage composes a prompt with
no unsubstituted variables, only the build stage holds a write tool, every trigger path
resolves correctly, ungoverned repos and unknown stages are refused, and all four CI guard
rails actually fire when deliberately broken.

That last group matters most. It does not just assert the rules exist — it temporarily
grants `Write` to an analysis stage, puts the human gate into a prompt, drifts the docs,
and drifts the caller map, and checks that `validate.py` rejects each one. A guard rail
nobody has seen fail is not known to work.

Run this after changing any prompt, label, stage or script. It runs in CI too.

**To read what an agent will actually be sent:**

```bash
STAGE=2-architect TARGET_REPO=care-ecosystem/ai_agents ISSUE_NUMBER=1 \
PR_NUMBER=0 MODEL=claude-sonnet-5 RUN_URL=- RUNNER_TEMP=/tmp \
  python3 scripts/compose_prompt.py >/dev/null
less /tmp/agent-prompt.md
```

Do this before tuning a prompt. The composed prompt is ~14k characters and the stage file
is only the last third of it.

---

## Tier 2 — against real GitHub, still no agents

Uses your own `gh` auth. Reads and writes issue metadata; calls no model, costs nothing.

```bash
./scripts/sync-labels.sh care-ecosystem/ai_agents --dry-run   # look first
./scripts/sync-labels.sh care-ecosystem/ai_agents             # creates 12 labels
```

Then, on a throwaway issue:

```bash
gh issue create --repo care-ecosystem/ai_agents \
  --title "Test: add a --since flag to sync-labels.sh" \
  --body "sync-labels.sh has no way to only touch labels changed recently."

python3 scripts/state.py init --repo care-ecosystem/ai_agents --issue N
python3 scripts/state.py bump --repo care-ecosystem/ai_agents --issue N --max-iterations 2
python3 scripts/state.py bump --repo care-ecosystem/ai_agents --issue N --max-iterations 2
python3 scripts/state.py bump --repo care-ecosystem/ai_agents --issue N --max-iterations 2
echo "exit=$?"   # expect 3 — the rework cap, which is what stops runaway loops
```

Check the issue: one comment holding the state block, with a readable table under it.

**Test the human gate refusal without an agent.** This is the control the whole design
rests on, so it is worth seeing it refuse:

```bash
gh issue edit N --repo care-ecosystem/ai_agents --add-label agent:approved-to-build
GH_TOKEN=$(gh auth token) TARGET=care-ecosystem/ai_agents ISSUE=N PR=0 \
STAGE=4-senior-dev MAX_ITER=2 MAX_DIFF=2000 python3 scripts/guard.py
```

Because *you* applied it, this prints `run=true` and `Build gate approved by <you>`. If a
bot had applied it, it would print `run=false` and an error. To see the other branch, have
the App apply the label after tier 3 is set up.

---

## Tier 3 — one stage in CI, dry run, real tokens

Needs the [setup](./setup.md) done: the GitHub App, three secrets, the model variable.
This is the first tier that spends money. Keep it cheap:

1. Set `dry_run: true` for the repo in `config/repos.yml`. Agents post their output and
   change **no labels**, so nothing chains and nothing advances.
2. Push the branch and merge it, or point `agents_ref` at it.
3. Fire one stage by hand:

```bash
gh workflow run pipeline.yml --repo care-ecosystem/ai_agents \
  -f stage=1-product-owner -f issue_number=N -f model=claude-haiku-4-5
gh run watch --repo care-ecosystem/ai_agents
```

Read the comment it posts. Then judge it against the stage's own `SPEC.md` quality gates —
for stage 1: are all seven headings there, is the cheapest-yes rung named, do the
acceptance criteria include a failure path, and is there any implementation detail that
should not be there?

Repeat per stage, tuning `agent_pipeline/<stage>/PROMPT.md` in the private rules repo
between runs. **This is the whole
prompt-tuning loop, and it is where the real work is.** A stage that produces weak output
here will produce weak output in the chain, only later and after five other stages have
built on it.

Every run uploads the guard's decision and a prompt trace as an artifact, kept 90 days —
download it when output surprises you.

On a **private** repository that trace is the composed prompt itself. On a **public** one it
is a digest — stage, model, rules commit, and the prompt's sha256 — because an artifact is
readable by anyone who can read the repository, and the prompts are private (`bugs/BUG-0017`).
To see what a public run was actually given, check the rules repo out at the commit named in
the trace and recompose; the trace carries the command, and the sha256 tells you whether you
rebuilt the same thing.

---

## Tier 4 — the full chain

Only once each stage is good on its own. Set `dry_run: false`, open a real issue, add
`agent:ready`, and watch.

### The happy path

Confirm, in order:

- each stage removes its own trigger label before adding the next
- the pipeline **stops** at `agent:arch-recommended` and writes no code
- adding `agent:approved-to-build` yourself releases stage 4
- a **draft** pull request appears on `agent/issue-N`
- both review stages comment
- `agent:signed-off` lands and the pull request is **still unmerged and still a draft**

### The negative tests, which matter more

A pipeline that works when everything goes right is not yet known to be safe.

| Test | Do this | Expect |
|---|---|---|
| Kill switch | Add `agent:halt` mid-flight, then apply the next trigger label | The run starts, the guard skips it with a notice, no model is called |
| Rework cap | Force `agent:changes-requested` three times | `agent:failed` + `agent:halt`, and a comment explaining it stopped |
| Human gate | Have the App apply `agent:approved-to-build` (e.g. via a test workflow using the App token) | `guard.py` refuses with an error naming the bot. **If this ever builds, stop and fix it before anything else.** |
| Stalled stage | Set `max_turns: 1` for a stage and run it | `agent:failed` and a comment, not silence |
| Missing secret | Remove `CLAUDE_CODE_OAUTH_TOKEN` | A named failure, not a green run |
| Size gate | Open a pull request over `max_diff_lines` | Review stages skip with a notice |
| Orphan PR | Remove `Closes #N` from a PR body, apply `agent:in-review` | The resolver refuses and says why |

### What to watch on the first real run

Cost, in the Actions logs and your Claude usage. A full pass is roughly 150k–400k tokens,
stage 4 dominating. If one stage is far outside that, its turn budget or tool allowlist is
wrong.

---

## What none of this tells you

Whether the agents are **good**. Every tier above tests the machinery: that the right
prompt reaches the right model with the right permissions and the labels move. None of it
tests whether stage 1 writes a requirement worth building from, or whether stage 5 finds
real defects.

That needs the golden sets described in each `SPEC.md` — past issues and pull requests
with known-good outcomes to compare against. **They do not exist yet.** Until they do,
tier 3 with a human reading every output is the only evidence available, and claims about
quality should be stated as unmeasured.
