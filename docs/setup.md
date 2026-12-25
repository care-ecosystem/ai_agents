# Setup

> Reference for the four things that must exist. If you want a linear path with the
> expected output at each step, read [walkthrough.md](./walkthrough.md) instead — it
> covers all of this in order and says what to do when a step misbehaves.

Four things, once. The pipeline refuses to run with a named error if any is missing,
rather than running half-configured.

---

## 1. A GitHub App

**This is not optional, and it is the step people skip.** The default `GITHUB_TOKEN`
cannot trigger other workflows. A label it applies raises no event, so stage ① would
finish, apply `agent:spec-ready`, and nothing would happen. The pipeline would appear to
work and then silently stop. The App token is what makes the chain a chain.

1. Go to **Settings → Developer settings → GitHub Apps → New GitHub App** on the
   `care-ecosystem` organisation.
2. Name it something a reader will recognise in a comment thread — `care-agents`.
   Homepage URL can be this repository.
3. Uncheck **Webhook → Active**. It does not need one.
4. Repository permissions:
   - **Issues**: Read and write
   - **Pull requests**: Read and write
   - **Contents**: Read and write
   - **Metadata**: Read-only
5. Create it. Note the **App ID** (6-7 digits, near the top of the next page).
6. On that page scroll to **Private keys** → **Generate a private key**.

   You do not create this file — GitHub generates the key pair, keeps the public half,
   and sends you the private half as a download. It lands in `~/Downloads` named
   `<app-slug>.<date>.private-key.pem`, for example
   `care-agents.2026-12-24.private-key.pem`.

   **It is shown once.** There is no way to download it again. If you lose it, generate
   another and delete the old one from that same page — an App may hold several keys and
   any of them works, which is also why a forgotten key is a live credential.
7. **Install App** → select the repositories it governs. Start with `ai_agents` only.

Give it no permission it does not need. This account can write to your repositories and
its comments carry your organisation's name.

## 2. Secrets

On each governed repository, or once at the organisation:

First check the downloaded key is intact. A truncated or re-saved `.pem` is a common
cause of a confusing auth failure later:

```bash
KEY=~/Downloads/care-agents.*.private-key.pem
head -1 $KEY     # -----BEGIN RSA PRIVATE KEY-----
openssl rsa -in $KEY -noout -check    # RSA key ok
```

If `head` shows anything else, or `openssl` complains, download a fresh key rather than
trying to repair it.

Then set the three secrets. The private key is passed as a **file**, not a string — it is
multi-line and must include the `BEGIN`/`END` lines:

```bash
gh secret set AGENT_APP_ID            --repo care-ecosystem/ai_agents --body "1234567"
gh secret set AGENT_APP_PRIVATE_KEY   --repo care-ecosystem/ai_agents < $KEY
gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo care-ecosystem/ai_agents
gh secret set AGENT_RULES_REPO        --repo care-ecosystem/ai_agents --body "owner/rules-repo"
```

`CLAUDE_CODE_OAUTH_TOKEN` is the same secret `care_ci` already uses. Get one with
`claude setup-token`, which prints a token to paste at the prompt.

`AGENT_RULES_REPO` names the private repository holding the prompts and the CARE rules —
see step 4. It is a **secret** rather than a variable only because this repository is
public and so are its Actions logs: GitHub masks secrets and prints variables verbatim.

**Set all four at the organisation, not on each repository.** Callers pass what they can
see with `secrets: inherit`, so a secret that exists only here reaches no other governed
repo. If the organisation's secret visibility is set to private repositories only, it will
not reach `care`, `care_fe` or any other public target either:

```bash
gh secret set AGENT_APP_ID --org care-ecosystem --visibility all --body "1234567"
```

**Then delete the key file.** It can write to your repositories, and `~/Downloads` is a
poor place to keep that:

```bash
rm $KEY
```

Deleting it locally is safe — the secret is already stored in GitHub, and if you ever
need the key again you generate a new one rather than recovering this one.

## 3. The model variable

```bash
gh variable set AGENT_MODEL --org care-ecosystem --body "claude-sonnet-5"
```

One variable moves every stage in every repository between models, with no commit here
and no change in any caller — the pattern from `care_ci`. A stage can override it in
`config/stages.yml`; stages ①–③ run acceptably on `claude-haiku-4-5` and cost much less.

## 4. The rules repository

The six stage prompts, `_shared/contract.md`, `_shared/context.md` and the CARE rulesets all
live in a **private** repository, under `agent_pipeline/` and `care_all_skills/references/`.
This repository is public and holds the mechanism only. The engine checks the private one out
at run time into `.rules/`, read-only.

Two things must be true or no stage can run at all — without the checkout there are no prompts:

1. `AGENT_RULES_REPO` is set (step 2), to `owner/repo`.
2. **The GitHub App is installed on the rules repository as its own installation.** The token
   minted for the target repo cannot read a repository under a different account, however
   widely the App is installed. This is [BUG-0010](../bugs/BUG-0010-rules-token-wrong-installation.md),
   and it failed silently until the engine started checking.

The run says which it was. `::notice::CARE rules loaded: .rules/…` means both are right.

> **No access-level step any more.** This repository used to be private, which needed
> `actions/permissions/access` widening before anything else could call it. It is public now —
> the only arrangement GitHub permits when the callers are public, which `care`, `care_fe` and
> the `care_*` fleet all are. See
> [BUG-0016](../bugs/BUG-0016-private-control-plane-not-callable.md). The setting is rejected
> outright on a public repository:
> `Access policy only applies to internal and private repositories.`

## 5. Labels

```bash
./scripts/sync-labels.sh care-ecosystem/ai_agents --dry-run   # look first
./scripts/sync-labels.sh care-ecosystem/ai_agents
```

Existing labels are updated, never deleted.

---

## Adding a repository

Both steps are required. Either alone does nothing: the config without the caller is
never triggered, and the caller without the config is refused by the engine.

1. Add it to `config/repos.yml`, with its `verify` commands and a `gate`. Leave the gate
   at `human-gated`. Set `dry_run: true` for the first few issues.
2. Copy `install/caller-workflow.yml` into the target repo at
   `.github/workflows/agent-pipeline.yml`.
3. `./scripts/sync-labels.sh owner/repo`
4. Install the GitHub App on that repository, and make sure the three secrets reach it.

## Checking it works

```bash
python3 scripts/validate.py --list        # the state machine, as configured
gh workflow run pipeline.yml \
  -f stage=1-product-owner -f issue_number=1    # fire one stage by hand
```

Run single stages by hand, with `dry_run: true`, until the output is worth trusting.
That is the whole prompt-tuning loop, and it is much cheaper than finding out at stage ④.

## What it costs

A full six-stage pass on a small issue is roughly 150k–400k tokens depending on how much
of the repository the agents read. Stage ④ dominates. Things that reduce it: `haiku` for
stages ①–③, a lower `max_diff_lines`, and a `max_iterations` of 1.
