# BUG-0017 · The run trace publishes the prompts the split just made private

**State:** 🟡 **WORKAROUND** 2026-12-25 — fixed in the engine, 13 artifacts still public ·
**Severity: High** · **Found** 2026-12-25 ·
**Affects:** every run in a public repository, which is now all of them

## What happens

[1fa267d](../../commits/1fa267d) moved the six stage prompts out of this repository and into a
private one, so that this repository could be made public without publishing the judgment. It
was made public the same day.

The prompts are still published. Every run uploads them:

```bash
$ gh api repos/care-ecosystem/ai_agents/actions/artifacts \
    --jq '.artifacts[] | [.name, .size_in_bytes, .expires_at] | @tsv' | head -3
agent-4-senior-dev-issue3-1       7636   2027-03-24T15:57:45Z
agent-2-architect-issue3-1        7735   2027-03-24T14:25:54Z
agent-1-product-owner-issue3-1    7885   2027-03-24T14:14:19Z

$ gh api repos/care-ecosystem/ai_agents/actions/artifacts/17780984576/zip > a.zip
$ unzip -q a.zip && head -3 agent-prompt.md
# The contract

You are one stage in a six-stage pipeline that takes a GitHub issue from a one-line
```

18,132 bytes: `_shared/contract.md`, `_shared/context.md` and `4-senior-dev/PROMPT.md`, in full,
on a public repository, downloadable by anyone, for 90 days.

Thirteen of them. All current, none expired.

## Why

Two facts that are each unremarkable and together undo the split:

1. **A called workflow's job runs in the caller's repository.** The artifact is attached to the
   caller's run, not to the control plane's.
2. **Artifacts follow the repository's read access.** Public repository, public artifacts. There
   is no per-artifact visibility setting.

`.github/workflows/agent-stage.yml` has uploaded `${{ runner.temp }}/agent-prompt.md` since the
observability step was added, under the `AI_Learnings/05-agents` requirement that every run leave
a trace. That was correct while every repository in the picture was private. Making the control
plane public — the fix for [BUG-0016](./BUG-0016-private-control-plane-not-callable.md) — turned
it into a publication channel, and nothing in that change pointed at this file.

The thirteen artifacts were written while `ai_agents` was private. They became public when the
repository did: visibility is evaluated at download time, not at upload time. Changing a
repository's visibility republishes every artifact it is still holding.

## Impact

The private rules repository buys nothing for any stage that has run. The prompts are the
judgment — the thing the split existed to keep private — and they are readable by anyone who can
find the run.

It would also have got worse quietly. Every future run against `care`, `care_fe` or any `care_*`
plugin would have published the current prompts to a public repository, and nothing in the run
would have said so.

## How to see it

```bash
gh api repos/<any governed repo>/actions/artifacts \
  --jq '.artifacts[] | select(.expired == false) | .name'
```

Any `agent-*` name on a public repository is a published prompt.

## Fix

**In the engine, 2026-12-25.** The run still leaves a trace; on a public repository that trace is
a digest instead of the prompt:

- a new step decides whether the run is publicly visible, from
  `github.event.repository.private`. **Unknown counts as public** — being wrong that way costs an
  artifact nobody can read, being wrong the other way publishes the prompts;
- `scripts/compose_prompt.py` writes the prompt in full on a private run, and on a public one
  writes the stage, model, dry-run state, rules commit and the prompt's **sha256**;
- a new step records the rules repository's commit SHA, which is what makes the digest worth
  keeping: with the rules repo and that commit, the exact prompt rebuilds byte for byte and the
  sha256 proves it. Verified locally — recomposing from the redacted trace's own instructions
  reproduced `3be483f9…6532f70f`.

Two checks in `scripts/selftest.sh` assert both halves: a public run must not contain a line of
the real prompt, and a private run must still contain the whole thing. The second matters as much
as the first — redacting always would pass a one-sided test and lose the trace entirely.

## What is still open

**The thirteen existing artifacts are still public.** Deleting them is irreversible and they are
the only record of those runs, so they are kept until someone decides. To remove them:

```bash
for id in $(gh api repos/care-ecosystem/ai_agents/actions/artifacts \
              --jq '.artifacts[] | select(.expired==false) | .id'); do
  gh api --method DELETE repos/care-ecosystem/ai_agents/actions/artifacts/$id
done
```

Download them first if the traces are wanted; they cannot be recovered afterwards.

## What this says

The split was reviewed as a change to where files live. It was also a change to who can read the
run, and the run writes files. **Making a repository public is not only about the repository —
it republishes everything GitHub is still storing on its behalf**, including artifacts uploaded
when it was private, and logs.
