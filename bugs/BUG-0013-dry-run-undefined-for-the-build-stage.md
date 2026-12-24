# BUG-0013 · Dry run told the code-writing stage to write code

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was High** · **Found** 2026-12-24 ·
**Affects:** stage 4 · **Found by inspection before stage 4 was ever run**

## What happens

Every stage in dry run received the same instruction:

> **DRY RUN.** Do all the work and **post your output as a comment exactly as you normally
> would**… Dry run changes one thing only: begin the comment with `**DRY RUN**` and change no
> labels at all.

For stages 1, 2, 3, 5 and 6 that is right — their output *is* a comment.

For stage 4 it is wrong in the worst available way. Its output is **a branch and a draft pull
request**. "Do all the work and post your output as normal" instructs it to write code. The only
thing dry run would have held back is the label.

## Why it matters more than it reads

`dry_run: true` is what `docs/roadmap.md` tells you to leave on for days while tuning prompts,
and `docs/walkthrough.md` step 7 turns it on before anything costs money. The whole point is
that nothing can escape while the prompts are untrusted.

The one stage that can modify a repository was the one stage the setting did not actually
restrain. Somebody tuning stage 4's prompt in what they believed was a safe mode would have found
branches and draft pull requests appearing in the target repo.

Nothing downstream would have caught it either: the engine's `verify_posted.py` checks a comment
appeared, and a stage 4 run that opened a PR *and* commented would have passed.

## How this was found

Not by a run. By asking, before running stage 4 for the first time, what `dry_run` actually means
for a stage whose output is not a comment — the only one of the thirteen bugs so far found by
inspection rather than by something going wrong.

That is worth noting: stage 4 is the riskiest stage and had never executed. Every other bug was
found by running something. This one would have been found by running it too, which is exactly
the problem.

## Resolution

`scripts/compose_prompt.py` now emits a different dry-run notice for `4-senior-dev`:

> **DRY RUN — WRITE NO CODE.** Do all the thinking… then **post that as a comment**, saying which
> files you would touch, what you would add to each, which tests you would write, and what you
> are unsure about.
>
> **Create no branch. Write no file. Open no pull request. Change no label.** … If you create a
> branch, the run has failed its purpose even if the code is good.

This also makes a dry run of stage 4 genuinely useful rather than merely safe: a plan naming
files and tests is the right thing for a human to read before trusting the stage with a commit.

## Made structural, not just instructed

The instruction above is a request, and dry run is the mode people tune prompts in — which is
exactly when a prompt is least trustworthy. So `scripts/stage_env.py` now **withholds the write
tools entirely** when `dry_run` is set:

```
::notice::Dry run: withheld Write, Edit, Bash(git:*), Bash(gh pr create:*) from 4-senior-dev.
          It can read and comment, and cannot change the repository.
```

The stage keeps everything it needs to read the repo and post its plan. It cannot write a file,
make a commit, or open a pull request, whatever the prompt says or fails to say.

Both halves are tested: the self-test asserts stage 4 **can** write with `dry_run` off and
**cannot** with it on, restoring the config either way.
