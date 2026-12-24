# BUG-0008 · A stage's output is discarded — the run goes green and nothing is posted

**State:** 🟡 **WORKAROUND** 2026-12-24 — detection fixed in the engine; the prompt
change that should stop it happening is not yet re-verified ·
**Severity: High** · **Found** 2026-12-24 · **Affects:** every stage on a manual run

## What happens

Stage 1 against issue #2, Haiku, dry run:

```json
{ "type": "result", "subtype": "success", "is_error": false,
  "num_turns": 11, "total_cost_usd": 0.0806777, "permission_denials_count": 0 }
```

A clean success. Eleven turns. Eight cents. And:

```
$ gh issue view 2 --repo care-ecosystem/ai_agents --json comments --jq '.comments|length'
0
```

**Nothing was posted.** `permission_denials_count: 0`, so no tool was blocked — the agent
simply never called one that would publish anything.

## Why

The agent wrote its requirement as its **final assistant message**, expecting the action to
publish it. That is what `track_progress` does — and `track_progress` is disabled on
`workflow_dispatch` ([BUG-0004](./BUG-0004-track-progress-rejects-dispatch.md)), so the
message went nowhere.

This is precisely the trap `care_ci/.github/workflows/plugin-review.yml` documents:

> *Without it the action posts nothing and Claude's final message is discarded — the review
> runs, costs money, and vanishes.*

That lesson was carried into the engine's comments and then undone by the fix for BUG-0004.
The reasoning at the time — "every stage prompt posts its output with `gh issue comment`,
so nothing is lost" — was wrong: the prompts *asked* for a comment, but never said that a
reply is not one.

## Impact

Every manual run in dry run produces nothing, at full cost. Dry run is where
`docs/roadmap.md` phase 3 says to spend days tuning prompts. The whole tuning loop silently
produced no output.

Worth noting what did **not** catch this: the run was a genuine success by every signal the
engine has — the agent did not error, did not hit its budget, was denied no tool. Only
counting the comments revealed it.

## How to see it

```bash
gh workflow run pipeline.yml --repo care-ecosystem/ai_agents \
  -f stage=1-product-owner -f issue_number=2 -f model=claude-haiku-4-5
# wait, then:
gh issue view 2 --repo care-ecosystem/ai_agents --json comments --jq '.comments|length'
```

`0` after a successful run is the bug.

## Workaround in place

`agents/_shared/contract.md` gained a section stating plainly that the reply is discarded,
that output must be written to a file and posted with `gh issue comment --body-file`, and
that the agent must verify the comment landed and apply `agent:failed` if it did not. The
dry-run notice now says posting is the entire point of the run.

**This is a workaround, not a fix: it asks the model to behave.** It has not been
re-verified on a real run yet.

## Detection, fixed in the engine

The engine no longer depends on the agent choosing to post. `scripts/guard.py` records the
comment count before the agent runs, and `scripts/verify_posted.py` compares it afterwards:

```
##[error]1-product-owner finished but published nothing. The agent most likely wrote its
##[error]output as its reply instead of posting it -- a reply is discarded, so the work
##[error]and the cost are gone.
```

It applies `agent:failed` and fails the job. It runs in dry run too, which is the mode
where a silent stage is otherwise invisible.

This makes the failure loud. It does not make it stop happening — that depends on the
prompt change above, which is unverified.

## Still open

- The prompt fix is unverified. The next stage-1 run is the test.
- A remaining option if the prompt proves unreliable: have the engine read the action's
  `claude-execution-output.json` and post the final message itself. That would make
  publishing structural rather than instructed, and is the right answer if a model ever
  again decides its reply was enough.
