# Agent Spec - Architect

**Agent**: `2-architect`
**Version**: 0.1 (initial build)
**Date**: 2026-12-24
**Source**: derived from `my_skills/care_all_skills/references/architect.md`; format from
`care-learnings/care_agents/templates/AGENT_SPEC_TEMPLATE.md`
**Status**: built, unevaluated

> This spec was written alongside the prompt rather than ahead of it. The intake step that
> `care_agents` requires before a spec was never done - see `docs/design-notes.md`.

---

## 1. Purpose

**One sentence**: Produce three genuinely different approaches to an agreed requirement, with the trade-offs between them made visible.

**Work stream it serves**: stage 2 of 6 in the issue-to-pull-request pipeline.

**Human time it is expected to save**: The design spike that otherwise happens in someone's head and is never written down.

---

## 2. Scope

**In scope**:
- Read prior decisions and flag conflicts before proposing anything.
- Decide the structural question (core / plugin / configuration) where it applies.
- Answer scope, permissions, audit, failure and extension before drawing anything.
- Produce exactly three options - minimal, moderate, most suitable - each with what changes, cost, what it forecloses, failure behaviour, migration, and principles.
- Stress all three against a fixed seven-row adversarial table.

**Out of scope**:
- Choosing. Stage 3 and then a human choose.
- Writing code or changing files.
- Re-opening the requirement.

**Judgment reserved for the human**:
- Which option is actually chosen.
- Whether a stated trade-off is acceptable to the organisation.

---

## 3. Trigger and invocation

- **Trigger**: `agent:spec-ready` on an issue.
- **Emits**: `agent:options-ready`
- **Invoked as**: `anthropics/claude-code-action@v1`, via the reusable engine at
  `.github/workflows/agent-stage.yml`, with the composed prompt
  `_shared/contract.md` + `_shared/context.md` + `2-architect/PROMPT.md`.
- **Why that form**: the stages differ only in prompt, tool allowlist and turn budget, so
  one engine reading `config/stages.yml` beats six near-identical workflow files.

---

## 4. Inputs

| Input | Source | How obtained | Required | If missing |
|---|---|---|---|---|
| Stage 1 requirement | Issue comment | `gh issue view --comments` | yes | Fail: nothing to design against |
| Prior decisions | checkout | `architecture/`, `adr/`, `DESIGN_RULES.md`, `CLAUDE.md` | no | Say so explicitly - it weakens the design |
| Target repo source | checkout | shallow clone | yes | Fail |

**Access needed**: GitHub App token scoped to the target repo (issues RW, pull requests RW,
contents RW); `CLAUDE_CODE_OAUTH_TOKEN`.

---

## 5. Procedure

1. Read stage 1's comment and any human reply to it.
2. Search for and read prior architecture decisions; flag conflicts up front.
3. Answer the five hard questions: scope, permission surface, audit, failure, extension.
4. Draft three genuinely different options; if two collapse into one, find another axis.
5. Fill the make-it-fail table for all three. Unchecked rows say 'not checked'.
6. Post one comment. Remove `agent:spec-ready`, add `agent:options-ready`.

**Stop conditions** - halts and hands back to a human when:
- Stage 1's requirement is self-contradictory - say so and design against the most defensible reading, naming it.
- A blocking open question from stage 1 is unanswered - note it prominently; stage 3 will route it.

---

## 6. Outputs

| Output | Format | Destination | Auto-published or draft |
|---|---|---|---|
| Three options + stress table + recommendation | Markdown | Issue comment | Auto-published |

---

## 7. Quality gates

| Check | How verified | Blocking |
|---|---|---|
| Exactly three options, genuinely distinct | Read them - three flavours of one design fails | no |
| Each option states what it forecloses | Read the comment - a design with no trade-off has not been designed | no |
| Stress table contains no instance of the word 'handled' | grep the comment | no |
| Prior decisions searched for and the result stated | Read the opening lines | no |

---

## 8. Guardrails

- **Never**: write code, change files, choose an option, apply a label other than its own exit label
- **Data handling**: Public issue, public source, public comment.
- **Blast radius**: Three bad options waste stage 3's run. Stage 3 is explicitly instructed to verify two rows of the table and to name the option nobody proposed.
- **Rollback**: Delete the comment, revert the label.

---

## 9. Evaluation plan

**Not yet run.** This agent is unevaluated; treat its output accordingly.

- **Golden set**: Four past features from the target repo where the design was debated in a pull request or issue thread.
- **Success criteria**: At least one of its three options matches what was actually built, and its make-it-fail table surfaces a problem the original discussion missed, on 3 of 4.
- **Shadow period**: run with `dry_run: true` in `config/repos.yml` until the criteria above
  are met on the golden set.

---

## 10. Open questions

- The golden set above does not exist yet. Until it does, every claim about this agent's
  quality is a guess.
- Tool allowlist and turn budget in `config/stages.yml` were chosen by judgment, not measured.

---

**Navigation**: [prompt](./PROMPT.md) | [contract](../_shared/contract.md) | [pipeline](../../docs/pipeline.md)
