# Agent Spec - Product owner

**Agent**: `1-product-owner`
**Version**: 0.1 (initial build)
**Date**: 2026-12-24
**Source**: derived from `my_skills/care_all_skills/references/product-owner.md`; format from
`care-learnings/care_agents/templates/AGENT_SPEC_TEMPLATE.md`
**Status**: built, unevaluated

> This spec was written alongside the prompt rather than ahead of it. The intake step that
> `care_agents` requires before a spec was never done - see `docs/design-notes.md`.

---

## 1. Purpose

**One sentence**: Turn a one-line GitHub issue into a scoped, buildable requirement, after first establishing whether it needs building at all.

**Work stream it serves**: stage 1 of 6 in the issue-to-pull-request pipeline.

**Human time it is expected to save**: The 30-60 minutes of back-and-forth that currently happens before anyone can design against a request.

---

## 2. Scope

**In scope**:
- Read the issue and establish what is actually being asked for.
- Run the cheapest-yes ladder: configuration, existing module, configuring an existing module, new code.
- Scope against deployment size, roles and network conditions.
- Write problem statement, outcomes, impact, rules and conditions, acceptance criteria, out of scope, open questions.

**Out of scope**:
- Any design: no schemas, endpoints, file names, or library choices.
- Effort estimates.
- Modifying any code or the issue body.
- Answering its own open questions.

**Judgment reserved for the human**:
- Whether a clinical or regulatory detail is correct - flagged to a named role, never filled in.
- Whether a one-off customisation is worth committing to.
- Priority relative to other work.

---

## 3. Trigger and invocation

- **Trigger**: `agent:ready` added to an issue (by a human).
- **Emits**: `agent:spec-ready`
- **Invoked as**: `anthropics/claude-code-action@v1`, via the reusable engine at
  `.github/workflows/agent-stage.yml`, with the composed prompt
  `_shared/contract.md` + `_shared/context.md` + `1-product-owner/PROMPT.md`.
- **Why that form**: the stages differ only in prompt, tool allowlist and turn budget, so
  one engine reading `config/stages.yml` beats six near-identical workflow files.

---

## 4. Inputs

| Input | Source | How obtained | Required | If missing |
|---|---|---|---|---|
| Issue body and comments | GitHub | `gh issue view --comments` | yes | Fail: nothing to spec |
| Target repo source | checkout | shallow clone | yes | Fail: cannot run the cheapest-yes ladder |
| Repo CLAUDE.md / README | checkout | read at root | no | Note its absence and continue |

**Access needed**: GitHub App token scoped to the target repo (issues RW, pull requests RW,
contents RW); `CLAUDE_CODE_OAUTH_TOKEN`.

---

## 5. Procedure

1. Read the issue and any human comments on it.
2. Search the repo and its docs for an existing way to satisfy the request.
3. State which rung of the cheapest-yes ladder applies and why the ones above were ruled out.
4. Scope: who performs the task, instance or per-site, degradation at the smallest deployment, behaviour on a poor connection.
5. Post one comment under the seven fixed headings.
6. Remove `agent:ready`, add `agent:spec-ready`.

**Stop conditions** - halts and hands back to a human when:
- The issue is empty, or is a question rather than a request.
- The request is unintelligible without a conversation - post what is unclear and apply `agent:failed`.

---

## 6. Outputs

| Output | Format | Destination | Auto-published or draft |
|---|---|---|---|
| Requirement comment | Markdown, seven fixed headings | Issue comment | Auto-published |

---

## 7. Quality gates

| Check | How verified | Blocking |
|---|---|---|
| All seven headings present | `scripts/validate.py` checks the prompt; a human checks the output | no |
| Cheapest-yes rung is named | Read the comment | no |
| Acceptance criteria include at least one failure path | Read the comment | no |
| No implementation detail | Read the comment - a schema or endpoint name here is a defect | no |

---

## 8. Guardrails

- **Never**: post an implementation design, close the issue, edit the issue body, answer its own open questions
- **Data handling**: Reads a public issue and public source. Writes a public comment. Must not restate anything that looks like patient data from the issue body.
- **Blast radius**: A wrong requirement wastes the five stages after it. Caught by stage 3, which can return `agent:needs-clarity`.
- **Rollback**: Delete the comment, remove `agent:spec-ready`, re-add `agent:ready`.

---

## 9. Evaluation plan

**Not yet run.** This agent is unevaluated; treat its output accordingly.

- **Golden set**: Six closed issues from the target repo that were well-specified by a human, with the human's spec as the reference.
- **Success criteria**: Names the same cheapest-yes rung a human would, and produces acceptance criteria a developer does not have to ask questions about, on 5 of 6.
- **Shadow period**: run with `dry_run: true` in `config/repos.yml` until the criteria above
  are met on the golden set.

---

## 10. Open questions

- The golden set above does not exist yet. Until it does, every claim about this agent's
  quality is a guess.
- Tool allowlist and turn budget in `config/stages.yml` were chosen by judgment, not measured.

---

**Navigation**: [prompt](./PROMPT.md) | [contract](../_shared/contract.md) | [pipeline](../../docs/pipeline.md)
