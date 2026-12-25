# ai_agents

Control plane for a label-driven agent pipeline on GitHub issues. Six agents take an
issue from a one-line request to a reviewed pull request, with a human gate before code
is written and a human merge at the end.

Read [docs/pipeline.md](docs/pipeline.md) before changing anything here.

## What is where

- **The prompts are not in this repo.** `agent_pipeline/<stage>/PROMPT.md` (what an
  agent is told — the judgment), its `SPEC.md`, and `agent_pipeline/_shared/` (the
  contract and context primer prepended to every stage) live in the **private rules
  repo**, named by the `AGENT_RULES_REPO` secret and checked out at run time into
  `.rules/`. This repo is public and holds the mechanism only.
- `config/stages.yml` — the state machine as data. **The single source of truth.**
- `config/repos.yml` — governed repositories and their terms.
- `.github/workflows/agent-stage.yml` — the engine, called by every target repo.
- `scripts/` — guard, state, prompt composition, label sync, validation.

## Invariants

These are not preferences. CI fails on the first two; the engine enforces the third.

1. **Only `4-senior-dev` may hold a write tool.** Granting `Write` or `Edit` to any other
   stage fails `scripts/validate.py`.
2. **No prompt may apply `agent:approved-to-build`.** That is the human gate. CI greps
   for it.
3. **The gate is verified, not trusted.** `scripts/guard.py` reads the issue timeline and
   refuses to run stage ④ if a bot account applied the label.

## Changing things

**A prompt** — edit `agent_pipeline/<stage>/PROMPT.md` **in the private rules repo** and
commit to its `main`. Nothing changes here, and every governed repo picks it up on its
next run. Before trusting it: set `dry_run: true` in `config/repos.yml` and fire the
stage by hand with
`gh workflow run pipeline.yml -f stage=<stage> -f issue_number=<n>`.

**A stage, a label, or a budget** — edit `config/stages.yml`, then update
`docs/labels.md` and the `STAGES` map in `install/caller-workflow.yml`. The caller cannot
read the config (it runs in another repository), so it carries a copy and
`scripts/validate.py` checks the copy has not drifted.

**Always run `python3 scripts/validate.py` before committing.** It checks the config,
prompts, docs and caller still describe the same state machine.

## Gotchas

- **`target:`, never `on:`, in `config/stages.yml`.** YAML 1.1 parses a bare `on` key as
  the boolean `true` and the value becomes silently unreadable.
- **`track_progress: true` is mandatory** on the Claude action. Without it the action
  posts nothing and the agent's final message is discarded — the stage runs, costs money
  and vanishes. Learned in `care_ci`.
- **The default `GITHUB_TOKEN` cannot trigger downstream workflows.** The GitHub App
  token is what makes the chain a chain. Removing it breaks the pipeline in a way that
  looks like success.
- **This repo is public; so is every run.** A called workflow's job runs in the
  *caller's* repository, and both its logs and its artifacts follow that repository's
  read access. Never write prompt or rules content into either — `compose_prompt.py`
  redacts the run trace when the run is public. See `bugs/BUG-0017`.
- Scripts are stdlib-only plus `pyyaml`, and shell out to `gh`.

## When you find a defect, file it

**Every change to this pipeline that uncovers a defect gets a file in `bugs/`.** Not a
line in a commit message, not a note in a doc — a file, written while the symptom is still
confusing, following the shape in [bugs/README.md](bugs/README.md). The convention is
`care_aws_template/bugs/`, deliberately, so the two read the same.

What does not belong there: a mistake caught and fixed before it was committed or run.
That is a design iteration. A defect earns a file once it has reached `main` or produced a
real run.

After filing or closing one, update the tables in `bugs/README.md` and the open-bug list in
`currentstatus/README.md`.

## Keep currentstatus/ current

`currentstatus/README.md` is the first thing a person reads. Rewrite it whenever something
material changes — a stage starts working, a bug opens or closes, a phase completes. It
carries a date; a stale date is worse than no page.

## Honesty

Nothing here has been evaluated. The golden sets in each `SPEC.md` do not exist. When
asked how well an agent works, say that it is unmeasured rather than quoting the success
criteria in its spec — those are targets, not results.
