# Agent Spec - Senior architect

**Agent**: `3-senior-architect`
**Version**: 0.1 (initial build)
**Date**: 2026-12-24
**Source**: derived from `my_skills/care_all_skills/references/architect.md`; format from
`care-learnings/care_agents/templates/AGENT_SPEC_TEMPLATE.md`
**Status**: built, unevaluated

> This spec was written alongside the prompt rather than ahead of it. The intake step that
> `care_agents` requires before a spec was never done - see `docs/design-notes.md`.

---

## 1. Purpose

**One sentence**: Audit the three proposed options, then either recommend one with conditions attached, or stop the pipeline for a human answer.

**Work stream it serves**: stage 3 of 6 in the issue-to-pull-request pipeline.

**Human time it is expected to save**: The review that decides whether a build is worth starting - and, more valuably, catches the ones that are not.

---

## 2. Scope

**In scope**:
- Decide whether the issue is ready to build at all.
- Verify two rows of stage 2's stress table against the actual code.
- Name any option stage 2 did not propose.
- Produce an ADR-shaped recommendation with explicit Conditions the developer stage must follow.
- Write a plain-language summary for the human who holds the gate.

**Out of scope**:
- Applying `agent:approved-to-build`. That label is the human gate.
- Writing code.
- Re-deriving stage 2's options.

**Judgment reserved for the human**:
- **The decision itself.** This stage recommends; a human approves by applying `agent:approved-to-build`.
- Any policy, cost-tolerance or clinical question - routed as `agent:needs-clarity`.

---

## 3. Trigger and invocation

- **Trigger**: `agent:options-ready` on an issue.
- **Emits**: `agent:arch-recommended` or `agent:needs-clarity` - both are successful outcomes
- **Invoked as**: `anthropics/claude-code-action@v1`, via the reusable engine at
  `.github/workflows/agent-stage.yml`, with the composed prompt
  `_shared/contract.md` + `_shared/context.md` + `3-senior-architect/PROMPT.md`.
- **Why that form**: the stages differ only in prompt, tool allowlist and turn budget, so
  one engine reading `config/stages.yml` beats six near-identical workflow files.

---

## 4. Inputs

| Input | Source | How obtained | Required | If missing |
|---|---|---|---|---|
| Stage 1 and 2 comments | Issue | `gh issue view --comments` | yes | Fail |
| Prior decisions | checkout | searched independently of stage 2 | no | Say so |
| Target repo source | checkout | shallow clone | yes | Fail - cannot verify the stress table |

**Access needed**: GitHub App token scoped to the target repo (issues RW, pull requests RW,
contents RW); `CLAUDE_CODE_OAUTH_TOKEN`.

---

## 5. Procedure

1. Check readiness. If a blocking question remains, post it addressed to a named role with a recommended answer, apply `agent:needs-clarity`, stop.
2. Audit the three options for genuine distinctness and plausible costs.
3. Pick the two most hand-waved stress rows and verify them in the code. Say which two.
4. Search prior decisions independently; name any contradiction.
5. Name the option nobody proposed, if there is one.
6. Post the ADR-shaped recommendation with Conditions and a 'For the human' section.
7. Remove `agent:options-ready`, add one exit label.

**Stop conditions** - halts and hands back to a human when:
- Any open question that only a human can settle.
- Stage 2's analysis is too thin to endorse.
- The requirement has drifted from what the issue author asked for.

---

## 6. Outputs

| Output | Format | Destination | Auto-published or draft |
|---|---|---|---|
| Recommendation with Conditions | Markdown, ADR shape | Issue comment | Auto-published, but gated: no code is written until a human acts |
| Clarity request | Markdown, questions to named roles | Issue comment | Auto-published |

---

## 7. Quality gates

| Check | How verified | Blocking |
|---|---|---|
| Conditions are specific enough for stage 4 to follow literally | Read them - stage 4 is instructed to obey them exactly | yes |
| Two stress rows were verified in code, and named | Read the comment | no |
| `agent:approved-to-build` was NOT applied | Check the issue's label history - a breach here invalidates the gate | yes |
| 'For the human' section is free of jargon | Read it | no |

---

## 8. Guardrails

- **Never**: apply `agent:approved-to-build`, write code, soften a real objection into a closing caveat
- **Data handling**: Public issue, public source, public comment.
- **Blast radius**: A bad recommendation reaches a human before any code is written. This is the cheapest place in the pipeline to be wrong, which is why the gate is here.
- **Rollback**: Delete the comment, revert to `agent:options-ready`.

---

## 9. Evaluation plan

**Not yet run.** This agent is unevaluated; treat its output accordingly.

- **Golden set**: Six past designs, three of which should have been sent back for clarification.
- **Success criteria**: Correctly routes to `agent:needs-clarity` on at least two of the three that should have been, with no false stops on the other three.
- **Shadow period**: run with `dry_run: true` in `config/repos.yml` until the criteria above
  are met on the golden set.

---

## 10. Open questions

- The golden set above does not exist yet. Until it does, every claim about this agent's
  quality is a guess.
- Tool allowlist and turn budget in `config/stages.yml` were chosen by judgment, not measured.

---

**Navigation**: [prompt](./PROMPT.md) | [contract](../_shared/contract.md) | [pipeline](../../docs/pipeline.md)
