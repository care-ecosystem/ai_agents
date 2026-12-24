# BUG-0007 · A guard-rail test silently stopped testing anything

**State:** 🟢 **FIXED** 2026-12-24 · **Severity: was Medium** · **Found** 2026-12-24 ·
**Affects:** `scripts/selftest.sh`

## What happens

After raising the turn budgets ([BUG-0005](./BUG-0005-turn-budget-too-low.md)):

```
Guard rails actually fire
  FAIL  CI rejects a write tool on an analysis stage (it was accepted, and should not be)
```

## Why

The test proves that CI rejects a `Write` tool on a stage that must not have one. It
injected the tool with a literal string replacement:

```python
s.replace("    tools:\n      - Bash(gh issue edit:*)\n    max_turns: 15", ...)
```

Raising `max_turns` from 15 to 30 made that snippet stop existing. The injection matched
nothing, so `config/stages.yml` was never broken, so `validate.py` correctly passed — and
the test, which expects a failure, reported one.

## Impact

The loud failure is the good case. The dangerous one is the near miss: had the edit been
subtler, the injection would still have silently matched nothing, the test would have gone
on **passing while checking nothing**, and the repo's central safety invariant would have
been unguarded with a green tick next to it.

A second, smaller defect sits behind this one: the commit went out because the self-test
was invoked as `./scripts/selftest.sh | tail -2`, and the pipe discards the exit code, so
the `&&` chain continued past a failing test.

## How to see it

```bash
./scripts/selftest.sh; echo "exit=$?"
```

Run it without a pipe. `exit=1` is the signal; `| tail` hides it.

## Resolution

The injection now goes through the YAML parser rather than matching text, and asserts it
landed before asserting that CI catches it:

```bash
python3 -c "...d['stages']['1-product-owner'].setdefault('tools',[]).append('Write')..."
grep -q 'Write' config/stages.yml || { echo "  FAIL  the injection did not apply"; }
```

A test that cannot tell "the thing I guard against did not happen" from "I did not test"
is not a test.
