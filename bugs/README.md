# bugs/

**Things that are broken.** One file per bug, newest id highest. Add one the moment a
defect is found — before the cause is known, while it still looks confusing.

Convention borrowed from `care_aws_template/bugs/`, deliberately, so the two read the same.

## The rule for this repo

**Every change to this pipeline that uncovers a defect gets a bug file.** Not a mention in
a commit message, not a line in a doc — a file here, with the symptom as it actually
appeared. That applies to defects found in the pipeline itself and to defects the agents
produce once they are running.

What does *not* belong here: mistakes caught and fixed before the code was ever committed
or run. Those are design iterations, not bugs. A defect earns a file once it has reached
`main` or produced a real run.

## States

| State | Means |
|---|---|
| 🔴 `OPEN` | Confirmed, not fixed |
| 🟡 `WORKAROUND` | Mitigated, cause still present. **Still counts as open** |
| 🟢 `FIXED` | Fixed **and verified**, with the evidence in the file |
| ⚪ `WONTFIX` | Deliberate. Needs a reason and a name |

## Adding one

Copy the shape of any existing file. The four sections that are not optional:

- **What happens** — observed, not inferred. Paste the actual error.
- **Impact** — in terms of what a person loses, not which component misbehaved.
- **How to see it** — a command someone else can run.
- **State** — and the date it changed.

> A bug written only after it was understood loses the part worth keeping: what it looked
> like before anyone knew.

---

## Open

| | Bug | State | Where |
|---|---|---|---|
| [BUG-0019](./BUG-0019-split-switched-off-the-invariant-ci-enforces.md) | **The split switched off the invariant CI says it enforces** — a stage-1 `Write` grant passed CI for a day. Invariant 1 restored; invariant 2 cannot be checked in CI at all | 🟡 **WORKAROUND** | every config change |
| [BUG-0017](./BUG-0017-run-trace-publishes-the-private-prompts.md) | **The run trace publishes the prompts the split just made private** — fixed in the engine; 13 artifacts are still public and deleting them is irreversible | 🟡 **WORKAROUND** | every public target |
| [BUG-0020](./BUG-0020-secrets-set-on-the-control-plane-only.md) | **The secrets were set on the control plane, which is the one repo that does not need them** — a called workflow inherits the *caller's* secrets, and the caller has none | 🔴 **OPEN** | every target but the control plane |

## Closed

| | Bug | Fixed |
|---|---|---|
| [BUG-0016](./BUG-0016-private-control-plane-not-callable.md) | A public repo cannot call a private control plane — and the real CARE repos are all public. The control plane is public now, and a run has reached the engine | 2026-12-25 |
| [BUG-0018](./BUG-0018-rules-repo-named-in-a-public-repo.md) | The private rules repo was named in the now-public control plane — in a bug file and in a hard-coded path | 2026-12-25 |
| [BUG-0015](./BUG-0015-control-plane-token-scoped-to-target.md) | The control plane could only be read when it *was* the target — so the pipeline worked on exactly one repo | 2026-12-24 |
| [BUG-0014](./BUG-0014-dry-run-notice-buried-at-the-end.md) | Stage 4's dry run correctly wrote nothing, and also published nothing — the notice was last, after its own contradiction | 2026-12-24 |
| [BUG-0013](./BUG-0013-dry-run-undefined-for-the-build-stage.md) | Dry run told stage 4 to "post your output as normal" — whose output is a branch and a pull request | 2026-12-24 |
| [BUG-0012](./BUG-0012-prescribed-checklist-silently-replaced.md) | Stage 2 replaced all seven prescribed stress rows with invented ones, and dropped a required heading | 2026-12-24 |
| [BUG-0011](./BUG-0011-ladder-had-no-heading-to-live-under.md) | The cheapest-yes ladder had nowhere to be written, so it silently vanished from the output | 2026-12-24 |
| [BUG-0010](./BUG-0010-rules-token-wrong-installation.md) | The rules repo was fetched with a token scoped to a different installation, so the CARE rules never loaded — silently | 2026-12-24 |
| [BUG-0008](./BUG-0008-agent-output-discarded.md) | A stage finished clean and published nothing — its reply was discarded | 2026-12-24 |
| [BUG-0009](./BUG-0009-contract-told-stages-to-write-files.md) | The contract told every stage to write a file; five of six are forbidden from doing so | 2026-12-24 |
| [BUG-0007](./BUG-0007-negative-test-became-a-noop.md) | A guard-rail test silently stopped testing anything after an unrelated edit | 2026-12-24 |
| [BUG-0006](./BUG-0006-failed-agent-reported-green.md) | A failed agent produced a successful run with no annotation, in dry run | 2026-12-24 |
| [BUG-0005](./BUG-0005-turn-budget-too-low.md) | Stage 1 died at turn 16 of 15 before posting | 2026-12-24 |
| [BUG-0004](./BUG-0004-track-progress-rejects-dispatch.md) | `track_progress` is rejected on `workflow_dispatch`, breaking the prompt-tuning loop | 2026-12-24 |
| [BUG-0003](./BUG-0003-preflight-step-never-applied.md) | A patch claimed to add the credentials check and silently added nothing | 2026-12-24 |
| [BUG-0002](./BUG-0002-required-secrets-kill-at-startup.md) | A missing secret killed the run at startup with no job, log or annotation | 2026-12-24 |
| [BUG-0001](./BUG-0001-caller-missing-id-token.md) | Callers did not grant `id-token: write`, so **every** run died at startup | 2026-12-24 |
