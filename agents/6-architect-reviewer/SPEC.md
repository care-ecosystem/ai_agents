# Agent Spec - Architect, reviewing

**Agent**: `6-architect-reviewer`
**Version**: 0.1 (initial build)
**Date**: 2026-12-24
**Source**: derived from `my_skills/care_all_skills/references/architect.md`; format from
`care-learnings/care_agents/templates/AGENT_SPEC_TEMPLATE.md`
**Status**: built, unevaluated

> This spec was written alongside the prompt rather than ahead of it. The intake step that
> `care_agents` requires before a spec was never done - see `docs/design-notes.md`.

---

## 1. Purpose

**One sentence**: Check that the pull request is the change that was approved, and that the system it leaves behind is one we can live with.

**Work stream it serves**: stage 6 of 6 in the issue-to-pull-request pipeline.

**Human time it is expected to save**: The architectural review that usually does not happen at all.

---

## 2. Scope

**In scope**:
- Check the diff against stage 3's Conditions, one at a time.
- Check whether stage 5's Broken findings were addressed.
- Stress the merged system against a fixed adversarial list.
- State what the change forecloses and what it costs to maintain.
- Draft a decision-log entry if the change sets a precedent.
- Issue the final verdict label.

**Out of scope**:
- Merging or approving.
- Repeating stage 5's correctness review.
- Editing anything.

**Judgment reserved for the human**:
- **Whether the code is actually good enough to merge.** `agent:signed-off` is a recommendation; no human has read the code at that point.
- Whether a stated consequence is acceptable to the organisation.

---

## 3. Trigger and invocation

- **Trigger**: `agent:dev-reviewed` on a pull request.
- **Emits**: `agent:signed-off` or `agent:changes-requested`
- **Invoked as**: `anthropics/claude-code-action@v1`, via the reusable engine at
  `.github/workflows/agent-stage.yml`, with the composed prompt
  `_shared/contract.md` + `_shared/context.md` + `6-architect-reviewer/PROMPT.md`.
- **Why that form**: the stages differ only in prompt, tool allowlist and turn budget, so
  one engine reading `config/stages.yml` beats six near-identical workflow files.

---

## 4. Inputs

| Input | Source | How obtained | Required | If missing |
|---|---|---|---|---|
| Stage 3 Conditions | Issue comment | `gh issue view --comments` | yes | Cannot check for drift - say so and review the rest |
| Stage 5 findings | PR comments | `gh pr view --comments` | yes | Fail |
| The diff and working tree | checkout | `fetch-depth: 0` | yes | Fail |
| Prior decisions | checkout | searched independently | no | Say so |
| Iteration count | state block | `scripts/state.py` | yes | Needed to warn when the cap is one round away |

**Access needed**: GitHub App token scoped to the target repo (issues RW, pull requests RW,
contents RW); `CLAUDE_CODE_OAUTH_TOKEN`.

---

## 5. Procedure

1. Compare the diff against each Condition; mark satisfied, partial, or not satisfied with a file and line.
2. Check whether stage 5's Broken findings were addressed. Unaddressed Broken means changes requested.
3. Run the seven-row make-it-fail list against the merged system.
4. State what this forecloses, what must now be maintained, and whether it is reversible.
5. Search prior decisions; name any contradiction. Draft a decision-log entry if it sets a precedent.
6. Post the summary with exactly one of two verdicts, then move the label.

**Stop conditions** - halts and hands back to a human when:
- Stage 3's Conditions cannot be found - review what can be reviewed and say what was not checked.
- The iteration cap is one round away - say so prominently in the summary.

---

## 6. Outputs

| Output | Format | Destination | Auto-published or draft |
|---|---|---|---|
| Conditions table, stress table, costs, verdict | Markdown, five fixed headings | Pull request comment | Auto-published |
| Draft decision-log entry | Markdown, three lines | Inside the same comment | Draft for a human |

---

## 7. Quality gates

| Check | How verified | Blocking |
|---|---|---|
| Every Condition is addressed individually with a file and line | Read the table | yes |
| Drift from the approved approach is caught, or its absence stated | Compare against stage 3 | yes |
| The summary says plainly that no human has read the code | Read the verdict section | yes |
| Stress table contains no instance of the word 'handled' | grep the comment | no |
| `changes-requested` lists only things that must change | Read the list; preferences belong under 'optional' | no |

---

## 8. Guardrails

- **Never**: merge, approve, mark ready for review, treat `agent:signed-off` as an approval, post a security finding publicly
- **Data handling**: Public diff, public comments.
- **Blast radius**: A wrong sign-off hands a human a pull request labelled as agent-approved. Contained by the label meaning only 'two agents agree', stated in the summary, in docs/runbook.md, and on the label itself.
- **Rollback**: Delete the comment, remove the verdict label, re-add `agent:dev-reviewed`.

---

## 9. Evaluation plan

**Not yet run.** This agent is unevaluated; treat its output accordingly.

- **Golden set**: The same twelve pull requests as stage 5, four of which deviated from their approved design.
- **Success criteria**: Catches all four design deviations and signs off the rest without a false block.
- **Shadow period**: run with `dry_run: true` in `config/repos.yml` until the criteria above
  are met on the golden set.

---

## 10. Open questions

- The golden set above does not exist yet. Until it does, every claim about this agent's
  quality is a guess.
- Tool allowlist and turn budget in `config/stages.yml` were chosen by judgment, not measured.

---

**Navigation**: [prompt](./PROMPT.md) | [contract](../_shared/contract.md) | [pipeline](../../docs/pipeline.md)
