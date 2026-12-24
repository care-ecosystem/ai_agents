# Agent Spec - Senior developer, reviewing

**Agent**: `5-dev-reviewer`
**Version**: 0.1 (initial build)
**Date**: 2026-12-24
**Source**: derived from `my_skills/care_all_skills/references/reviewer.md`; format from
`care-learnings/care_agents/templates/AGENT_SPEC_TEMPLATE.md`
**Status**: built, unevaluated

> This spec was written alongside the prompt rather than ahead of it. The intake step that
> `care_agents` requires before a spec was never done - see `docs/design-notes.md`.

---

## 1. Purpose

**One sentence**: Review the pull request for correctness, legibility and proportionality, reporting each finding on the line it concerns.

**Work stream it serves**: stage 5 of 6 in the issue-to-pull-request pipeline.

**Human time it is expected to save**: The first-pass code review.

---

## 2. Scope

**In scope**:
- Three lenses: intent and legibility, correctness, approach and proportionality.
- A mechanical sweep for the defect classes that recur.
- Inline findings with severity and a concrete failure scenario.
- A summary comment with a verdict.

**Out of scope**:
- Editing, committing or pushing anything.
- Design questions - those are stage 6's.
- Pre-existing problems the diff did not touch.
- Style preferences where the repo has no stated convention.

**Judgment reserved for the human**:
- Whether the pull request is merged.
- Whether a Convention finding is worth blocking on.

---

## 3. Trigger and invocation

- **Trigger**: `agent:in-review` on a pull request.
- **Emits**: `agent:dev-reviewed`
- **Invoked as**: `anthropics/claude-code-action@v1`, via the reusable engine at
  `.github/workflows/agent-stage.yml`, with the composed prompt
  `_shared/contract.md` + `_shared/context.md` + `5-dev-reviewer/PROMPT.md`.
- **Why that form**: the stages differ only in prompt, tool allowlist and turn budget, so
  one engine reading `config/stages.yml` beats six near-identical workflow files.

---

## 4. Inputs

| Input | Source | How obtained | Required | If missing |
|---|---|---|---|---|
| The diff | git | `git diff BASE...HEAD` | yes | Fail |
| Working tree at head | checkout | `fetch-depth: 0` | yes | Fail - cannot check other callers |
| Stage 1 acceptance criteria | Issue comment | `gh issue view --comments` | yes | Review correctness only, and say so |
| Pull request body | GitHub | `gh pr view` | yes | Treated as a claim to verify, never as a reason to downgrade |

**Access needed**: GitHub App token scoped to the target repo (issues RW, pull requests RW,
contents RW); `CLAUDE_CODE_OAUTH_TOKEN`.

---

## 5. Procedure

1. State the layer, the claim, and the comparison target.
2. Run the three lenses over the diff.
3. Run the mechanical sweep as a separate pass.
4. Verify every candidate finding against the tree. Discard any without a file and line.
5. Post each surviving finding inline via `mcp__github_inline_comment__create_inline_comment`.
6. Post the summary comment. Remove `agent:in-review`, add `agent:dev-reviewed`.

**Stop conditions** - halts and hands back to a human when:
- The diff exceeds `max_diff_lines` - the engine skips this stage before it starts.
- The pull request has no linked issue, so there are no acceptance criteria - review correctness only and say so.

---

## 6. Outputs

| Output | Format | Destination | Auto-published or draft |
|---|---|---|---|
| Inline findings | GitHub review comments on specific lines | Pull request | Auto-published |
| Summary comment | Markdown, five fixed headings | Pull request | Auto-published |

---

## 7. Quality gates

| Check | How verified | Blocking |
|---|---|---|
| Every finding has a file, a line, and a concrete failure scenario | Read them - 'this could be a problem' is not a finding | yes |
| Findings were posted via the inline tool, not written as prose | Check the pull request for review comments - prose-only means the review did not happen | yes |
| Severity is one of Broken / Convention / Polish | Read the labels | no |
| No finding is a pre-existing untouched problem | Spot-check two findings against the base | no |
| Zero findings on a clean diff, stated in one line | Read the summary - manufactured findings are a defect in the review | no |

---

## 8. Guardrails

- **Never**: edit, commit, push, merge, approve, post a security finding publicly, manufacture findings to look thorough
- **Data handling**: Public diff, public comments. A security finding that would help an attacker is named but not described publicly.
- **Blast radius**: A missed defect reaches stage 6 and then a human. A false finding costs a rework round. The iteration cap bounds the second case.
- **Rollback**: Delete the comments, revert the label. No code is affected.

---

## 9. Evaluation plan

**Not yet run.** This agent is unevaluated; treat its output accordingly.

- **Golden set**: Eight merged pull requests with known post-merge defects, plus four that were clean.
- **Success criteria**: Finds at least 70% of the known defects, with no more than two false Broken findings across the twelve, and reports the four clean ones as clean.
- **Shadow period**: run with `dry_run: true` in `config/repos.yml` until the criteria above
  are met on the golden set.

---

## 10. Open questions

- The golden set above does not exist yet. Until it does, every claim about this agent's
  quality is a guess.
- Tool allowlist and turn budget in `config/stages.yml` were chosen by judgment, not measured.

---

**Navigation**: [prompt](./PROMPT.md) | [contract](../_shared/contract.md) | [pipeline](../../docs/pipeline.md)
