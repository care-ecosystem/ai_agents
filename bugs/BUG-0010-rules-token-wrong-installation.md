# BUG-0010 · The rules repo was fetched with a token that can never read it

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was High** · **Found** 2026-12-24 ·
**Affects:** every stage, whenever the rules repo lives under a different account

## What happens

With the rulesets merged to `main` and the App installed on the rules repo, stage 1 still ran
without them:

```
##[warning]No rules at .rules/care_all_skills/references/product-owner.md.
          The stage will run on its generic prompt
```

The run was **green**. The stage produced output. It simply knew nothing about CARE.

## Why

The engine mints one App token:

```
owner: care-ecosystem
repositories: ai_agents
```

`actions/create-github-app-token` issues a token for **one installation**. The rules repo is
under a *different account* from the target — it is not named here, see
[BUG-0018](./BUG-0018-rules-repo-named-in-a-public-repo.md) — so it is a **different
installation**, and a token minted for `care-ecosystem` cannot read it no matter how the App is
installed there.

The rules checkout then 404s, `continue-on-error` swallows it, and the pipeline carries on.

Worth being clear about the sequence: the setup instruction given was "install the App on the
rules repo", which the user did correctly. It could never have worked, because the engine was
asking the wrong token to do it. The instruction was wrong, not the setup.

## Impact

The entire CARE-knowledge half of the pipeline was inert while reporting success. Everything
downstream of it — the rulesets, the per-stage mapping, `check_rules.py` — was correct and
untested, because nothing it produced ever reached a model.

The warning added in the previous commit is the only reason this surfaced in one run rather than
being mistaken for a bad ruleset.

## How to see it

```bash
gh run view <id> --repo care-ecosystem/ai_agents --log | grep -E "No rules at|CARE rules loaded"
```

## Resolution

A second token, minted for the rules repo's own installation and scoped read-only to that one
repository:

```yaml
- name: Mint the rules token
  uses: actions/create-github-app-token@v2
  with:
    owner: ${{ steps.rulestgt.outputs.owner }}
    repositories: ${{ steps.rulestgt.outputs.name }}
    permission-contents: read
```

`continue-on-error`, so a rules repo the App cannot reach still degrades to the generic prompt
rather than failing the stage. The warning now names both possible causes instead of only the
installation.

## Note for any future rules repo

Two installations are required, not one: the target repo, and the rules repo. If they share an
owner, one installation covers both — which is the argument for moving the rulesets into
`care-ecosystem` eventually.
