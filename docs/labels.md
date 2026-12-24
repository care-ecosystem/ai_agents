# Labels

The label is the state. There is no database: what a label says is what the pipeline
believes. `scripts/sync-labels.sh` creates them from `config/stages.yml`, and
`scripts/validate.py` checks this page still documents all of them.

Colour carries meaning: **blue** the pipeline is working, **green** it is waiting on a
person, **yellow** it needs an answer, **red** it has stopped.

## Stage labels

| Label | Applied by | Starts | Where |
|---|---|---|---|
| `agent:ready` | **a human** | ① product owner | issue |
| `agent:spec-ready` | ① | ② architect | issue |
| `agent:options-ready` | ② | ③ senior architect | issue |
| `agent:arch-recommended` | ③ | nothing — **waits for a human** | issue |
| `agent:needs-clarity` | ③ | nothing — **waits for a human** | issue |
| `agent:approved-to-build` | **a human** | ④ senior developer | issue |
| `agent:in-review` | ④ | ⑤ developer review | pull request |
| `agent:dev-reviewed` | ⑤ | ⑥ architect review | pull request |
| `agent:signed-off` | ⑥ | nothing — **waits for a human to merge** | pull request |
| `agent:changes-requested` | ⑥ | ④ again, as rework | pull request |

Each stage removes its own trigger before adding its exit label, so a stage fires once
per transition.

## Control labels

| Label | Meaning |
|---|---|
| `agent:halt` | Stop. No stage runs while this is present, anywhere on the issue or the pull request. Add it to anything that is misbehaving. |
| `agent:failed` | A stage could not finish, or the rework cap was hit. Blocks everything until a person removes it. The comment above it says what happened. |

## The two labels a human applies

**`agent:ready`** starts the pipeline.

**`agent:approved-to-build`** is the gate. It is the only thing that releases the stage
that writes code, and no agent may apply it. That is enforced in three places, not one:

1. Every stage prompt forbids it.
2. `scripts/validate.py` fails CI if any prompt contains an `--add-label` line mentioning it.
3. `scripts/guard.py` reads the issue timeline before the build stage runs and refuses if
   the label was applied by a bot account rather than a person.

The third is the one that matters, because it does not depend on a model doing as it is told.

## What `agent:signed-off` does not mean

It means two agents reviewed the code and neither objected. **No human has read it.** It is
not an approval, it does not merge anything, and it should not shorten your review — if
anything it should lengthen it, because everything upstream of it was also written by an
agent. See [runbook.md](./runbook.md).
