# BUG-0012 · Agents replace a prescribed checklist with one they invent

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was High** · **Found** 2026-12-24 ·
**Affects:** stage 2, and stages 3 and 6 by the same mechanism

## What happens

Stage 2's first ever run (51603594509, issue #3). The prompt hands it a table skeleton with seven
named rows:

```
| a user with the narrowest role | | | |
| a second tenant whose data must not cross | | | |
| something that wants to override this behaviour | | | |
| a downstream system that times out halfway through | | | |
| a migration run against a live database with existing rows | | | |
| 100× the expected row count | | | |
| a deployment with different regulatory requirements | | | |
```

It produced a seven-row table in which **none of the seven appeared**:

```
| User wants to onboard a new repo | … |
| User has 50 repos to manage | … |
| A repo is in config but caller workflow was never committed | … |
| `config/repos.yml` has YAML syntax error | … |
| `--verify` flag used but `gh` CLI not installed | … |
```

Separately, the required `Unknowns` heading was dropped entirely.

## Why this is dangerous rather than merely wrong

The substituted rows are *better* for this particular issue. A YAML syntax error is a real failure
mode for a config-listing tool; "a second tenant whose data must not cross" is not. Taken on its
own the output looks like good judgment.

It is not, because the seven rows are not a prompt for creativity — they are the specific
failures this platform actually suffers. On a CARE repo, "a second tenant" is the row that catches
the most expensive defect class there is, and "a migration against a live database with existing
rows" is the one that is unrecoverable. An agent willing to swap the list for its own on an infra
issue will do the same on a clinical one, where the rows it drops are the ones that matter.

The failure is invisible in the output. A reader sees a full seven-row stress table and concludes
the design was stressed.

## Impact

Two of the three design stages — 2, and 3 and 6 through the shared `design-reviewer.md` — could
produce a confident, well-formatted design review that never applied the platform's actual
failure list. No downstream stage would notice.

## How to see it

```bash
gh issue view <n> --repo <repo> --json comments --jq '.comments[-1].body' \
  | grep -c "second tenant"
```

`0` after a stage-2 run is the bug.

## Resolution

Both the stage 2 prompt and `care_all_skills/references/design-reviewer.md` now state that the
seven rows are **fixed and reproduced in full whatever the subject**, that `n/a` with a reason is
an acceptable answer for any of them, and that **extra rows go below the seven rather than
instead of them**. The domain-specific rows the agent invented are genuinely useful — they were
never the problem; replacing the list was.

The `Unknowns` omission is the same class as
[BUG-0011](./BUG-0011-ladder-had-no-heading-to-live-under.md). Stages 2, 5 and 6 now carry the
contract stage 1 gained there: a heading is never dropped, and one that does not apply is kept
with a line saying why.

## The pattern now visible across three bugs

BUG-0009, BUG-0011 and this one are all the same shape: **the agent produces something plausible
and locally sensible instead of the thing it was asked for**, and the output looks complete
either way. None was detectable by reading the agent's output on its own merits — each needed the
output compared against the instruction, line by line.

That comparison is what the `SPEC.md` quality gates are for, and it is the part of tuning that
cannot be skipped.
