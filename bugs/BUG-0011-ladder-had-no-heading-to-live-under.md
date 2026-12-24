# BUG-0011 · An instruction with nowhere to obey it, so the step vanished

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was Medium** · **Found** 2026-12-24 ·
**Affects:** stage 1, intermittently

## What happens

The cheapest-yes ladder is step 1 of the product-owner stage and the most valuable thing it
produces — if the answer is "configuration already does this", nobody needs to build anything.

Across three runs it appeared **twice and then not at all**:

| Run | Issue | Rung stated? |
|---|---|---|
| 51543965494 | #2 | no |
| 51561748210 | #2 | yes — smuggled under *Rules and conditions* |
| 51602368509 | #3 | **no mention of the ladder anywhere** |

The third run was *after* a commit specifically strengthening that instruction.

## Why

The prompt said two things that cannot both be obeyed:

> Post one comment on the issue with exactly these headings. **Do not add others.**

...listing seven headings, none of which was the ladder. And then:

> **State the rung in the requirement**, with a real reason per rung you ruled out.

There was nowhere to put it. On one run the agent smuggled it under *Rules and conditions*; on
another it dropped it. Both are reasonable responses to a contradictory instruction.

The commit that was meant to fix this made it worse: it added emphasis to an instruction that had
no home, so the agent had more pressure to do something it had no legal way to do.

**Same class as [BUG-0009](./BUG-0009-contract-told-stages-to-write-files.md)** — a prompt
instruction incompatible with another rule in the same prompt. That one was an instruction the
tool allowlist forbade; this is an instruction the output contract forbade. Neither is detectable
by reading the instruction on its own, which is why both survived review.

## Impact

The stage's single most valuable output was silently optional. A requirement that skips the ladder
looks complete — all seven headings present — while having never asked whether the thing needs
building at all.

## How to see it

```bash
gh issue view <n> --repo care-ecosystem/ai_agents --json comments \
  --jq '.comments[-1].body' | grep -ic rung
```

`0` after a stage-1 run is the bug.

## Resolution

`Cheapest yes` is now the **first of eight required headings**, and the output contract says a
heading that does not apply is kept with a line saying why, rather than dropped. The instruction
in step 1 now names the heading it belongs to instead of saying "in the requirement".

## The general lesson, worth more than the fix

Two of eleven bugs so far are an instruction contradicting another rule in the same prompt, and
neither was visible when reading the instruction itself.

When adding a requirement to a prompt, check it against the prompt's **output contract** and the
stage's **tool allowlist**. Ask: where exactly does the agent put this, and is it allowed to?
"Be sure to state X" with no home for X is not an instruction, it is a hope.
