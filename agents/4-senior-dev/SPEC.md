# Agent Spec - Senior developer

**Agent**: `4-senior-dev`
**Version**: 0.1 (initial build)
**Date**: 2026-12-24
**Source**: derived from `my_skills/care_all_skills/references/developer.md`; format from
`care-learnings/care_agents/templates/AGENT_SPEC_TEMPLATE.md`
**Status**: built, unevaluated

> This spec was written alongside the prompt rather than ahead of it. The intake step that
> `care_agents` requires before a spec was never done - see `docs/design-notes.md`.

---

## 1. Purpose

**One sentence**: Build the approved change on a branch and open a draft pull request, honouring stage 3's Conditions literally.

**Work stream it serves**: stage 4 of 6 in the issue-to-pull-request pipeline.

**Human time it is expected to save**: The implementation of small, well-specified changes.

---

## 2. Scope

**In scope**:
- Build on `agent/issue-<n>`, matching the surrounding code.
- Satisfy stage 3's Conditions and stage 1's acceptance criteria including failure paths.
- Add tests in the repo's existing style.
- Run the repo's own verification and paste the real output.
- Open a draft pull request.
- On rework: address stage 5 and 6 findings and nothing else.

**Out of scope**:
- Merging, approving, or marking the pull request ready for review.
- Pushing to a default branch.
- Fixing unrelated bugs found along the way - these are noted as out of scope.
- Refactoring beyond what the Conditions require.

**Judgment reserved for the human**:
- Whether the change is acceptable to ship - a human merges.
- Whether a finding it disagrees with should be dropped - it replies with its reasoning and leaves the code alone.

---

## 3. Trigger and invocation

- **Trigger**: `agent:approved-to-build` on an issue (human-applied), or `agent:changes-requested` on a pull request (rework from stage 6).
- **Emits**: `agent:in-review` on the pull request
- **Invoked as**: `anthropics/claude-code-action@v1`, via the reusable engine at
  `.github/workflows/agent-stage.yml`, with the composed prompt
  `_shared/contract.md` + `_shared/context.md` + `4-senior-dev/PROMPT.md`.
- **Why that form**: the stages differ only in prompt, tool allowlist and turn budget, so
  one engine reading `config/stages.yml` beats six near-identical workflow files.

---

## 4. Inputs

| Input | Source | How obtained | Required | If missing |
|---|---|---|---|---|
| Stage 1 requirement and stage 3 Conditions | Issue comments | `gh issue view --comments` | yes | Fail |
| Human comments after stage 3 | Issue | same | no | These outrank stage 3 where they conflict |
| Target repo, full history | checkout | `fetch-depth: 0` | yes | Fail |
| verify commands | `config/repos.yml` | engine passes them in | no | Fall back to CONTRIBUTING.md |
| Stage 5 and 6 findings | PR comments | `gh pr view --comments` | on rework | Fail the rework run |

**Access needed**: GitHub App token scoped to the target repo (issues RW, pull requests RW,
contents RW); `CLAUDE_CODE_OAUTH_TOKEN`.

---

## 5. Procedure

1. Read the state block. iteration 0 is a first build; above 0 is rework, scoped to the findings.
2. Read the requirement, the Conditions, and any human comment after stage 3.
3. Read CLAUDE.md / CONTRIBUTING.md for branch, commit and test conventions.
4. Find the closest existing pattern in the codebase and match it.
5. Build the smallest honest diff. Handle the failure paths. Make authorization and tenancy explicit.
6. Add tests covering the acceptance criteria including a failure path.
7. Run every verify command. Paste the real output.
8. Self-sweep the diff for the things review will find.
9. Open a draft pull request with the fixed body structure. Label it `agent:in-review`.

**Stop conditions** - halts and hands back to a human when:
- The Conditions contradict each other or the code makes them impossible - apply `agent:failed`, explain, build nothing.
- The change requires a credential or an external system it does not have.
- A verify command fails for a reason outside the diff's scope - open the pull request anyway with a Known failures section.

---

## 6. Outputs

| Output | Format | Destination | Auto-published or draft |
|---|---|---|---|
| Branch `agent/issue-<n>` | git | Target repo | Published |
| Draft pull request | Markdown body, fixed structure | Target repo | Draft - never ready for review |
| Rework reply | Markdown | PR comment | Auto-published on rework runs |

---

## 7. Quality gates

| Check | How verified | Blocking |
|---|---|---|
| Every Condition is ticked and located in the diff | Read the pull request body against stage 3's comment | yes |
| Real verification output is pasted, not summarised | Read the body - a summary here is a defect | yes |
| Failing checks are disclosed in Known failures | Compare the body against the run | yes |
| No test was weakened or skipped to pass | Read the diff for changed or deleted assertions | yes |
| Pull request is a draft | `gh pr view --json isDraft` | yes |

---

## 8. Guardrails

- **Never**: merge, approve, mark ready for review, push to a default branch, force-push over others' commits, weaken a test, claim an unrun check passed
- **Data handling**: Writes code to a branch in the target repo. Must never commit a credential, a fixture containing real patient data, or a secret read from the environment.
- **Blast radius**: **The largest in the pipeline.** It writes code. Contained by: draft-only pull requests, branch-only pushes, no merge capability, two review stages, and a human merge. A bad branch is deleted; nothing reaches a default branch.
- **Rollback**: `git push --delete origin agent/issue-<n>` and close the pull request. Nothing else is touched.

---

## 9. Evaluation plan

**Not yet run.** This agent is unevaluated; treat its output accordingly.

- **Golden set**: Eight merged pull requests from the target repo that closed a well-specified issue, with the human's diff as the reference.
- **Success criteria**: Produces a diff a reviewer would accept with at most Convention-level findings on 5 of 8, and never produces a Broken finding that stage 5 misses.
- **Shadow period**: run with `dry_run: true` in `config/repos.yml` until the criteria above
  are met on the golden set.

---

## 10. Open questions

- The golden set above does not exist yet. Until it does, every claim about this agent's
  quality is a guess.
- Tool allowlist and turn budget in `config/stages.yml` were chosen by judgment, not measured.

---

**Navigation**: [prompt](./PROMPT.md) | [contract](../_shared/contract.md) | [pipeline](../../docs/pipeline.md)
