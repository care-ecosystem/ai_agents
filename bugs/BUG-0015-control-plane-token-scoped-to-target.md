# BUG-0015 · The control plane could only be read when it *was* the target

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was Critical** · **Found** 2026-12-24 ·
**Affects:** every stage, on every repository except `ai_agents` itself

## What happens

The first run ever pointed at a repository other than the sandbox — stage 1 against
`care-ecosystem/care_radiology_test#1`:

```
✓ Check credentials are present
✓ Split the target repository
✓ Mint the agent token
✓ Check out the target repo (shallow)
X Check out the control plane
- Read the stage and repo configuration     (skipped)
- …everything after                          (skipped)
```

Dead at step 7 of 15. No prompt, no rules, no agent.

## Why

The engine minted one App token, scoped to the **target** repository:

```yaml
owner:        ${{ steps.tgt.outputs.owner }}
repositories: ${{ steps.tgt.outputs.name }}
```

and then used that same token to check out `care-ecosystem/ai_agents`, which holds the prompts.

While the target *was* `ai_agents`, those were the same repository and it worked. The moment the
pipeline was pointed anywhere else — the entire purpose of a control plane — the token could not
read the thing it needed most.

**This is the second instance of one root cause.**
[BUG-0010](./BUG-0010-rules-token-wrong-installation.md) was the same mistake for the rules repo.
That fix was applied narrowly to the rules checkout instead of to the class, so this one survived
and waited for the first cross-repo run.

## Impact

**The control plane did not work as a control plane.** Every governed repository other than the
sandbox would have failed identically, at the same step, before any model was called.

It was invisible for the whole build because every single run until this one targeted
`ai_agents`. The sandbox was not just an imperfect test of the CARE rules — it could not have
exposed this at all.

## How to see it

```bash
gh workflow run pipeline.yml --repo care-ecosystem/ai_agents \
  -f stage=1-product-owner -f issue_number=1 \
  -f target_repo=<any other governed repo>
```

Before the fix: fails at `Check out the control plane`.

## Resolution

A third token, minted read-only for `care-ecosystem/ai_agents`:

```yaml
- name: Mint the control plane token
  with:
    owner: care-ecosystem
    repositories: ai_agents
    permission-contents: read
```

**Deliberately not folded into the target token.** That one carries `contents: write`, and
widening it to include the control plane would let an agent edit its own prompts — a far worse
bug than the one being fixed.

Three tokens now, each scoped to exactly one repository and no wider than its job:

| Token | Repository | Access |
|---|---|---|
| agent | the target | read + write |
| control plane | `ai_agents` | read |
| rules | the rules repo | read |

## The rule this should have followed the first time

**Any checkout of a repository other than the target needs its own token.** Not "the rules repo
needs one" — that was the symptom. Had BUG-0010 been fixed as the class rather than the instance,
this would never have shipped.
