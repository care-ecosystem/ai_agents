# ai_agents

A label-driven agent pipeline for GitHub issues. Add `agent:ready` to an issue and a
chain of role-playing Claude agents takes it from a one-line request to an open, reviewed
pull request. A person approves the design before any code is written, and a person
merges.

**This repository is public and holds the mechanism only.** The prompts and the CARE rulesets
— the judgment — live in a private repo the engine checks out at run time. That split is not a
preference: GitHub only lets a **public** repository call reusable workflows from **public**
repositories, and the CARE fleet is public. Same pattern as
[`care_ci`](https://github.com/care-ecosystem/care_ci), which does it for plugin review.

This repository is the **control plane**: it holds the agent prompts, the state machine
and the engine. The repositories it governs hold a twenty-line caller workflow and
nothing else, so changing how an agent thinks is a commit here.

```
agent:ready ─▶ ① product owner ─▶ ② architect ─▶ ③ senior architect ─▶ ⏸ HUMAN
                                                                          │
   ⏸ HUMAN MERGES ◀─ ⑥ architect review ◀─ ⑤ dev review ◀─ ④ senior dev ◀─┘
```

**Where is this up to? → [currentstatus/](currentstatus/README.md)** — current state, what
to review, what is broken, what to do next.

**New here? [docs/walkthrough.md](docs/walkthrough.md)** — twelve steps from this repo's
current state to a merged agent-written pull request, with the expected output at each one.

[Pipeline](docs/pipeline.md) · [Labels](docs/labels.md) · [Setup](docs/setup.md) ·
[Testing](docs/testing.md) · [Runbook](docs/runbook.md) · [Roadmap](docs/roadmap.md) ·
[Design notes](docs/design-notes.md) · [Bugs](bugs/README.md)

## Read this before using it

**`agent:signed-off` is not an approval.** It means two agents reviewed the code and
neither objected. No person has read it, and everything upstream of it — the requirement,
the design, the code, both reviews — was also written by an agent. The
[runbook](docs/runbook.md#reviewing-a-pull-request-the-pipeline-produced) says how to
review one.

**Nothing here has been evaluated.** The golden sets described in each agent's `SPEC.md`
do not exist yet. Every claim about how well these agents work is currently a guess. Run
with `dry_run: true` until you have your own evidence.

## Layout

```
config/
  stages.yml      the state machine, as data. One source of truth.
  repos.yml       which repositories are governed, and on what terms
.github/workflows/
  agent-stage.yml the engine. One reusable workflow, all six stages.
  pipeline.yml    this repo's own caller, and the sandbox
  validate.yml    CI
install/          the drop-in caller for a target repository
scripts/          guard, state, prompt composition, label sync, validation

NOT here, by design -- fetched at run time from the private rules repo:
agent_pipeline/   the six agent definitions. The judgment lives there.
  _shared/        the contract and the context primer every stage inherits
  N-<role>/       PROMPT.md (what runs) + SPEC.md (what it is meant to do)
docs/
```

## Quickstart

```bash
pip install pyyaml
python3 scripts/validate.py --list            # the state machine, as configured
./scripts/sync-labels.sh owner/repo --dry-run # the labels it would create
```

Then follow [docs/setup.md](docs/setup.md): a GitHub App, three secrets, one variable,
the labels. The App is not optional — the default `GITHUB_TOKEN` cannot trigger the next
stage, so without it the pipeline stops after stage ① and looks like it worked.

## Governing a repository

Both steps, or nothing happens:

1. Add it to `config/repos.yml`.
2. Copy `install/caller-workflow.yml` into it as `.github/workflows/agent-pipeline.yml`.

Then `./scripts/sync-labels.sh owner/repo`, install the App there, and open an issue.

## The brakes

A pipeline that can write code needs to be stoppable by someone who is not reading the
logs. `agent:halt` on any issue or pull request stops everything immediately, checked
before any model is called. Beyond that: a rework cap, one run per issue, per-stage turn
and time budgets, a diff-size gate, a per-stage tool allowlist enforced in CI, and
`dry_run`.

The two that matter most:

- **Only stage ④ may write code.** CI fails if any other stage is granted `Write` or `Edit`.
- **Only a human may apply `agent:approved-to-build`.** The engine reads the issue
  timeline and refuses to build if a bot applied it — so the gate does not depend on a
  model following instructions.

## Where this came from

The role definitions are derived from `care_all_skills/references/`. The workflow
conventions — the reusable `workflow_call`, the org-variable model selection, and the
`track_progress` trap that silently discards a run's output — are from
`care_ci/.github/workflows/plugin-review.yml`. The spec format and the
judgment-stays-with-the-human rule are from `care-learnings/care_agents/`. The budget,
failure-mode and observability requirements are from `AI_Learnings/05-agents/`.

Where this departs from those, [docs/design-notes.md](docs/design-notes.md) says so and why.
