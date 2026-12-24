# BUG-0009 · The contract told every stage to write a file; most stages cannot

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was High** · **Found** 2026-12-24 ·
**Affects:** stages 1, 2, 3, 5, 6 — every stage except the build stage

## What happens

```json
{ "subtype": "success", "num_turns": 20, "total_cost_usd": 0.184,
  "permission_denials_count": 7 }
```

Twenty turns, eighteen cents, seven permission denials, and nothing posted. Six of the
seven denials were for `Write`.

The run before this one had `permission_denials_count: 0` and also posted nothing. The fix
for [BUG-0008](./BUG-0008-agent-output-discarded.md) turned a silent no-op into an
expensive, loud one.

## Why

BUG-0008's fix added this to `agents/_shared/contract.md`:

> Write your output to a file and post it with `--body-file`.

But `config/stages.yml` grants `Write` to **only** `4-senior-dev`, and
`scripts/validate.py` fails CI if any other stage has it. That restriction is deliberate
and correct — analysis and review stages must not be able to touch the working tree.

So the contract instructed all six stages to do something five of them are structurally
forbidden from doing. The agent tried anyway, six times, because the instruction was
emphatic and the alternative was not stated.

**The fix for one bug was written without checking it against the invariant that another
part of the system enforces.** Nothing caught it: the self-test checks that analysis
stages *lack* `Write`, and separately that prompts compose — nothing checks that the
prompts only ask for tools the stage actually has.

## Impact

Doubled the cost of a failing run ($0.08 → $0.18) and consumed two thirds of the turn
budget on denied calls. Had the budget been tighter it would have presented as
`error_max_turns` instead, pointing at the wrong cause entirely.

## How to see it

```bash
gh run view <id> --repo care-ecosystem/ai_agents --log | grep permission_denials_count
```

Anything above 0 means a prompt is asking for a tool the stage does not have.

## Resolution

The contract now posts through standard input, needing no file and no write tool:

```bash
gh issue comment <n> --repo <owner/repo> --body-file - <<'AGENTEOF'
...markdown...
AGENTEOF
```

and says plainly that most stages have no file-writing tool, so not to try.

## Worth doing, not done

`scripts/validate.py` could parse each prompt for the tools it instructs and check them
against that stage's allowlist. It would have caught this before a single run. The hard
part is that prompts name tools in prose, not in a parseable form — a cheap approximation
is to fail if an analysis stage's prompt contains the words `Write` or `Edit` as an
instruction.

A blunter check is already possible and worth adding: **fail the stage when
`permission_denials_count > 0`.** A denial means a prompt and an allowlist disagree, which
is always a defect in one of them.
