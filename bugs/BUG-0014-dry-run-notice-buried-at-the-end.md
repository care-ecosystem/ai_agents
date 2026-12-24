# BUG-0014 · Stage 4's dry run created nothing and published nothing

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was Medium** · **Found** 2026-12-24 ·
**Affects:** stage 4 in dry run; the other stages to a lesser degree

## What happens

Stage 4's first ever run (51619764897), triggered by a real label event, in dry run:

```
##[error]4-senior-dev finished but published nothing. The agent most likely wrote its
output as its reply instead of posting it -- a reply is discarded, so the work and the
cost are gone.
```

```
agent branches: 0
PRs total: 1   (unchanged -- the pre-existing one)
```

So the **good** half held: `stage_env.py` withheld the write tools, the agent created no
branch, wrote no file, opened no pull request. The structural fix from
[BUG-0013](./BUG-0013-dry-run-undefined-for-the-build-stage.md) worked exactly as intended.

The **bad** half: it also produced nothing a human could read.

## Why

The dry-run notice is appended to the end of the composed prompt — about 15,000 characters in.
For stages 1, 2 and 3 that is survivable, because the notice mostly agrees with the body: post a
comment, just prefix it.

For stage 4 the notice has to **contradict** everything above it. The body spends several hundred
words on branch naming, commit discipline, the pull request body structure and which label to
apply. Then one paragraph at the very end says: do none of that, write a plan instead.

The agent did the first half of that instruction (wrote nothing) and not the second (post the
plan). A reasonable outcome for an instruction that arrives last, after its own contradiction has
been elaborated at length.

## Impact

A dry run of the riskiest stage was safe but useless, which is the worst combination for the mode
you are meant to tune prompts in: it costs money, tells you nothing, and the run is green except
for one error line.

Caught only because `verify_posted.py` exists — which was itself built for
[BUG-0008](./BUG-0008-agent-output-discarded.md). Without it this would have looked like a
successful dry run that simply had nothing to say.

## Resolution

The dry-run notice is now **announced at the top as well as stated at the end**:

```
> **THIS IS A DRY RUN.** Read the note at the very end of this prompt before you do
> anything. It changes what you are being asked to produce, and it overrides the
> instructions in between.
```

The full instruction stays at the end, where the run's concrete details are. The banner exists
so the agent knows, before reading several hundred words of pull-request procedure, that the
procedure does not apply.

## The general point

An instruction that **contradicts** the body of a prompt cannot be placed last and left to win on
merit. Position carries weight. This is a different failure from BUG-0009, BUG-0011 and BUG-0012
— those were instructions with nowhere to be obeyed; this one had somewhere, but arrived after
its own contradiction had been argued at length.
