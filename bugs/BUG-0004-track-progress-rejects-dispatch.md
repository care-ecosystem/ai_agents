# BUG-0004 · `track_progress` is rejected on `workflow_dispatch`, breaking the tuning loop

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was High** · **Found** 2026-12-24 ·
**Affects:** every manual single-stage run

## What happens

The first run that reached the agent step:

```
X Action failed with error: track_progress is only supported for events:
  pull_request, issues, issue_comment, pull_request_review_comment,
  pull_request_review. Current event: workflow_dispatch
X Process completed with exit code 1
```

Everything before it worked: credentials, App token, both checkouts, config, guard, and a
13,912-character composed prompt.

## Why

The engine set `track_progress: true` unconditionally, copying `care_ci`, where it is
correct — that workflow only ever runs on `pull_request`. This one also runs on
`workflow_dispatch`, which the action rejects outright.

## Impact

`docs/walkthrough.md` step 8 and `docs/roadmap.md` phase 3 both tell you to tune each
stage's prompt by dispatching it by hand. **That loop did not work for any stage.** The
documented path from "scaffold exists" to "the agents are any good" was blocked.

## How to see it

```bash
gh workflow run pipeline.yml --repo care-ecosystem/ai_agents \
  -f stage=1-product-owner -f issue_number=2 -f model=claude-haiku-4-5
```

Before the fix, the agent step fails with the message above.

## Resolution

```yaml
track_progress: ${{ github.event_name != 'workflow_dispatch' }}
use_sticky_comment: ${{ github.event_name != 'workflow_dispatch' }}
```

Nothing of substance is lost on a manual run: every stage posts its output with
`gh issue comment` rather than relying on the action to publish a final message, so only
the progress checklist goes missing.

That reasoning turned out to be half true — see
[BUG-0008](./BUG-0008-agent-output-discarded.md), which this fix exposed.

**Verified:** the next run reached the model and executed 16 turns.
