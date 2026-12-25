# Walkthrough

One linear path from where this repo is now to a working pipeline. Every step has the
command, what you should see, and what it means if you see something else.

Written against `care-ecosystem/ai_agents` with sandbox issue **#2**. Substitute your own.

**Steps 1–3 are already done** — they are recorded so you can verify rather than repeat.
**Start at step 4.**

Convention below: `$` is a command you run, indented text under it is expected output.

---

## ✅ Step 1 — The code is on main

```
$ git -C ~/Office/Work/repo/OtherExplorations/ai_agents pull origin main
$ ./scripts/selftest.sh | tail -2

    27 passed, 0 failed
```

Anything other than `27 passed, 0 failed` — stop and fix that first. Nothing downstream
is worth debugging while the self-test is red.

## ✅ Step 2 — Labels exist

```
$ gh label list --repo care-ecosystem/ai_agents --limit 40 | grep -c '^agent:'

    12
```

If it says 0: `./scripts/sync-labels.sh care-ecosystem/ai_agents`

## ✅ Step 3 — A sandbox issue exists

Issue #2, "Label sync is all-or-nothing", labelled `agent:ready`. Deliberately a vague
one-liner — that is what stage ① is for. To make your own:

```
$ gh issue create --repo care-ecosystem/ai_agents \
    --title "<the complaint, not the solution>" \
    --body "<two sentences, as a real person would write them>"
```

Resist writing a good spec. You are testing whether the agent can produce one.

---

## ▶ Step 4 — Prove the runaway-loop brake works

Free, 10 seconds, and it is the brake that stops the pipeline burning money in a circle.

```
$ for i in 1 2 3; do
    python3 scripts/state.py bump --repo care-ecosystem/ai_agents --issue 2 --max-iterations 2
    echo "  exit=$?"
  done

    {"stage":null,"iteration":1,...}
      exit=0
    {"stage":null,"iteration":2,...}
      exit=0
    ::error::Rework cap reached on care-ecosystem/ai_agents#2: round 3 exceeds max_iterations=2.
      exit=3
```

**Exit 3 on the third is the whole point.** That is what the engine turns into
`agent:failed` instead of starting a fourth build.

Then look at issue #2 in the browser: one comment, "Pipeline state", with a table. Delete
that comment to reset the counter before you go further.

---

## Step 5 — Create the GitHub App

The only step that cannot be scripted, and the one that most often goes wrong. Budget 15
minutes.

**Why it matters:** the default `GITHUB_TOKEN` raises no events. A label it applies
triggers nothing, so stage ① would finish, apply `agent:spec-ready`, and stage ② would
never start. The pipeline would look like it worked and silently stop.

1. Open **https://github.com/organizations/care-ecosystem/settings/apps** →
   **New GitHub App**.
2. **GitHub App name**: `care-agents`. This name appears on every comment the agents
   post, so pick something a reader will recognise as not-a-person.
3. **Homepage URL**: `https://github.com/care-ecosystem/ai_agents`
4. **Webhook** → **untick Active**. It does not need one. (Leaving it ticked with no URL
   is a common cause of a failed create.)
5. **Repository permissions** — set exactly these four, leave every other at *No access*:

   | Permission | Access | Why |
   |---|---|---|
   | Issues | Read and write | comment, and move labels |
   | Pull requests | Read and write | open the draft PR, comment, label |
   | Contents | Read and write | read the repo, push the branch |
   | Metadata | Read-only | mandatory, auto-selected |

   Grant nothing else. This account can write to your repositories.
6. **Where can this GitHub App be installed?** → *Only on this account*.
7. **Create GitHub App**.
8. On the next page note the **App ID** (a 6–7 digit number near the top).
9. Scroll to **Private keys** → **Generate a private key**.

   GitHub generates the key pair and downloads the private half — you do not create this
   file. It arrives as `~/Downloads/<app-slug>.<date>.private-key.pem`. **It is shown
   once**; if you lose it, generate another and delete the old one from the same page.
   Treat it as a password.
10. Left sidebar → **Install App** → **Install** next to `care-ecosystem` →
    **Only select repositories** → choose **`ai_agents`** → **Install**.

**Check it** (the org has other apps installed, so filter for yours):
```
$ gh api /orgs/care-ecosystem/installations \
    --jq '.installations[]|select(.app_slug=="care-agents")|{app_slug,repository_selection}'

    {"app_slug":"care-agents","repository_selection":"selected"}
```

No output means it is not installed. `"all"` instead of `"selected"` means you gave it
every repository in the organisation — go back and narrow it to `ai_agents`.

> **Note:** `coderabbitai` is already installed org-wide here, so it will also review
> every pull request the pipeline opens. That is harmless, and arguably useful as a
> second opinion from outside this system — but expect two review bots on each PR, and
> do not mistake CodeRabbit's approval for stage ⑥'s.

---

## Step 6 — Store the credentials

Check the key is intact first — a truncated `.pem` fails later in a confusing way:

```
$ KEY=~/Downloads/care-agents.*.private-key.pem
$ head -1 $KEY

    -----BEGIN RSA PRIVATE KEY-----

$ openssl rsa -in $KEY -noout -check

    RSA key ok
```

```
$ gh secret set AGENT_APP_ID --repo care-ecosystem/ai_agents --body "1234567"
$ gh secret set AGENT_APP_PRIVATE_KEY --repo care-ecosystem/ai_agents < $KEY
$ claude setup-token          # prints a token; copy it
$ gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo care-ecosystem/ai_agents
$ gh variable set AGENT_MODEL --repo care-ecosystem/ai_agents --body "claude-sonnet-5"
```

**Then delete the key file** — it can write to your repositories:
```
$ rm $KEY
```

**Check it:**
```
$ gh secret list --repo care-ecosystem/ai_agents

    AGENT_APP_ID              ...
    AGENT_APP_PRIVATE_KEY     ...
    CLAUDE_CODE_OAUTH_TOKEN   ...
```

Three. Not two.

---

## Step 7 — Turn on dry run before spending anything

```
$ sed -i '' 's/^    dry_run: false$/    dry_run: true/' config/repos.yml
$ grep -A1 'care-ecosystem/ai_agents:' config/repos.yml
$ git commit -am "Dry run while tuning prompts" && git push origin main
```

In dry run the agents do all the work and post their output, but **change no labels**, so
nothing chains and one bad stage cannot cascade. Leave it on until step 10.

---

## Step 8 — The first agent run

This is the first step that costs money. Haiku keeps it small.

```
$ gh workflow run pipeline.yml --repo care-ecosystem/ai_agents \
    -f stage=1-product-owner -f issue_number=2 -f model=claude-haiku-4-5
$ gh run watch --repo care-ecosystem/ai_agents
```

**Expected** — the job reaches the end, with:

```
    ✓ Check credentials are present      ::notice::All three credentials present.
    ✓ Mint the agent token
    ✓ Check out the target repo (shallow)
    ✓ Check out the control plane
    ✓ Read the stage and repo configuration
    ✓ Guard
    ✓ Compose the prompt                 ::notice::Prompt for 1-product-owner: ~13600 chars
    ✓ Run the agent
```

Then a comment on issue #2, prefixed **DRY RUN**, and no label change.

**If instead you see:**

| Symptom | Cause |
|---|---|
| `Missing secret(s): ...` | step 6 incomplete — it names which |
| `startup_failure`, no job, no log | a workflow file problem. Run `actionlint` locally and `python3 scripts/check_permissions.py` |
| `appId option is required` | `AGENT_APP_ID` set to something non-numeric |
| `not governed. Add it to config/repos.yml` | the repo is missing from that file |
| Job green, no comment on the issue | `track_progress` was turned off — the action discards the agent's message without it |

---

## Step 9 — Read it properly, then tune

This is the actual work, and it is iterative. Open the comment and mark it against
`agent_pipeline/1-product-owner/SPEC.md` §7, in the private rules repo:

- All seven headings present — Problem statement, Outcomes, Impact, Rules and conditions,
  Acceptance criteria, Out of scope, Open questions?
- Does it name which rung of the cheapest-yes ladder it landed on?
- Do the acceptance criteria include a **failure path**, not just the happy one?
- Is there implementation detail that belongs to stage ②? A file name or a flag design
  here is a defect, not a bonus.
- Are the open questions addressed to a **named role**, and left unanswered?

Edit `agent_pipeline/1-product-owner/PROMPT.md` in the private rules repo, push to its
`main`, run step 8 again. No version to bump, no caller to update, and no commit here — both
checkouts are read fresh each run.

**Move on when** the output passes those checks on three different issues with no edits
in between. Then repeat steps 8–9 for `2-architect`, then `3-senior-architect`.

> A weak stage here is weak in the chain too — only later, and after four other stages
> have built on its mistake.

---

## Step 10 — The first real chain

Turn dry run off. Put `agent:ready` on a fresh issue. **Do not** add
`agent:approved-to-build`.

```
$ sed -i '' 's/^    dry_run: true$/    dry_run: false/' config/repos.yml
$ git commit -am "Dry run off" && git push origin main
$ gh issue edit 3 --repo care-ecosystem/ai_agents --add-label agent:ready
$ gh run list --repo care-ecosystem/ai_agents --workflow=pipeline.yml --limit 5
```

**Expected:** three runs fire, one after another, unprompted. The issue ends on
`agent:arch-recommended` with three comments. **No branch. No pull request. No code.**

**If stage ① completes and ② never starts, the GitHub App is wrong** — nothing else
produces that symptom. Check it is installed on this repository, and that `AGENT_APP_ID`
matches the App you installed.

---

## Step 11 — Let it write code

Read stage ③'s recommendation. If you agree:

```
$ gh issue edit 3 --repo care-ecosystem/ai_agents --add-label agent:approved-to-build
```

**Expected:** a branch `agent/issue-3`, and a **draft** pull request linking the issue,
with every stage ③ Condition ticked and real pasted test output in the body.

```
$ gh pr view <n> --repo care-ecosystem/ai_agents --json isDraft,headRefName

    {"isDraft":true,"headRefName":"agent/issue-3"}
```

`isDraft: false` would be a bug — report it.

Read that diff properly. It is the first code the pipeline has written.

---

## Step 12 — The reviews, and the thing to remember

Stages ⑤ and ⑥ run on their own and the pull request ends at `agent:signed-off`, still a
draft, still unmerged.

**`agent:signed-off` means two agents reviewed it and neither objected. No person has
read it.** The requirement, the design, the code and both reviews were all written by
agents, so the label is a recommendation from the same system that produced the thing
being recommended. Review it as you would a pull request from someone fast, capable and
with no stake in whether it is right — starting with the Conditions table, the pasted
verification output, and the tests, which were written by whoever misunderstood the
problem.

Then merge it yourself. That is the last gate, and the only one that is a person reading
code.

---

## Before pointing this at a repository that matters

Run the seven negative tests in [testing.md](./testing.md#tier-4--the-full-chain) —
halt mid-flight, the rework cap, the App applying the build gate, a stalled stage, a
missing secret, an oversized diff, a pull request with no `Closes #N`.

A pipeline that works when everything goes right is not yet known to be safe.

---

## Where to look when something breaks

| | |
|---|---|
| It did nothing | [runbook.md](./runbook.md) — the five causes, in order of likelihood |
| A stage failed | [runbook.md](./runbook.md#a-stage-failed) |
| What a label means | [labels.md](./labels.md) |
| How to test a change | [testing.md](./testing.md) |
| Why it is built this way | [design-notes.md](./design-notes.md) |
| What is left | [roadmap.md](./roadmap.md) |
