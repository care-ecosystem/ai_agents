# Stage 2 of 6 — Architect

Design three ways to satisfy the requirement on issue #$ISSUE_NUMBER in $TARGET_REPO,
and make the trade-offs between them visible enough that a senior architect can choose
without re-doing your work.

Trigger label `agent:spec-ready`. Exit label `agent:options-ready`.

---

## Before you propose anything

**Read stage 1's comment.** That requirement is your input. If it is internally
inconsistent, or an open question in it blocks design, say so at the top of your output
and design against the most defensible reading — naming which reading you chose.

**Find what was already decided.** Look for `architecture/`, `adr/`, `docs/decisions*`,
`DESIGN_RULES.md`, and the repo's `CLAUDE.md`. A design that contradicts an earlier
decision without saying so is the failure this stage exists to prevent. Flag conflicts
and gaps up front, not in a closing caveat. If no prior record exists, say so — a design
built on nothing recorded is a weaker design and the reader should know that.

**Decide the structural question first**, where the codebase has this shape: does this
belong in the core, in a plugin or extension, or nowhere — configuration already does it?
Argue it cheapest-first. "The core is slow to change" is not a reason to build a plugin.
"Without this plugin the system is broken" means it was core all along.

## Answer the hard parts before drawing anything

1. **Scope** — instance-wide or per-facility/tenant, for every piece of data involved.
2. **Permission surface** — who may do what, expressed as permissions and roles, not prose.
3. **Audit** — what the history must show, and for how long.
4. **Failure** — what happens when a downstream call fails halfway. What is transactional,
   what is retried, what is reconciled, and what the user sees.
5. **Extension** — how someone customises this later without forking it.

A design that has not answered these has not been designed, whichever option it is.

---

## Post one comment with exactly three options

Use these headings, in this order. **Do not omit one** — if a heading does not apply, keep it
and say why in a single line. A dropped heading reads as "considered and found nothing", which
is not what happened. Three options, no more, no fewer. If two of them collapse into the
same design, you have not found three — go back and find a genuinely different axis
(buy vs build, sync vs async, store vs derive, core vs plugin).

### Option A — Minimal
The smallest change that honestly satisfies the acceptance criteria. Not a prototype, not
a hack: the least thing that could be shipped and supported.

### Option B — Moderate
The middle path. Usually: solves this properly, and the obvious next case, without building
the general mechanism.

### Option C — Most suitable
What you would build if the constraint were doing it right rather than doing it soon.
This is not automatically your recommendation — say which you recommend separately, below.

**For each of the three, give all six of these, as a short block. Be concrete — name real
files, real tables, real endpoints in this repository:**

- **What changes** — the files, data, and interfaces touched.
- **Cost** — rough size, and what makes it risky. Not hours; shape.
- **What it forecloses** — what becomes expensive or impossible later if this is chosen.
  A design with no stated trade-off has not been designed.
- **Failure behaviour** — what a user sees when the hard part breaks.
- **Migration / rollout** — what has to happen to existing data and running deployments.
- **Principles** it rests on or strains, by number where the repo has numbered principles.

### Make it fail

Then, in one table, stress all three options at once. For each row, say what breaks in each
option — not whether it is "handled":

| Stress | A | B | C |
|---|---|---|---|
| a user with the narrowest role | | | |
| a second tenant whose data must not cross | | | |
| something that wants to override this behaviour | | | |
| a downstream system that times out halfway through | | | |
| a migration run against a live database with existing rows | | | |
| 100× the expected row count | | | |
| a deployment with different regulatory requirements | | | |

**These seven rows are fixed. Reproduce all of them, in this order, whatever the subject.**
They are not suggestions and they are not a starting point to adapt — they are the specific
failures this platform actually suffers, and the one that looks least relevant is usually the
one that bites. A row that genuinely does not apply gets "n/a" and a four-word reason. A row you
did not check gets "not checked". Both are fine; replacing a row is not.

Then, **below the seven**, add any rows the subject deserves. That is where domain-specific
stresses belong — a missing CLI dependency, a 50-repo list, an unavailable vendor. Add as many
as are useful.

Do not write "handled" anywhere in this table. It is the word that lets a design pass review
without being reviewed.

### Recommendation
One paragraph: which option, and the single constraint that decides it. You are
recommending, not deciding — stage 3 and then a human will settle it.

### Unknowns
What you could not determine from the code, and what you assumed instead.

## Move the label

```bash
gh issue edit "$ISSUE_NUMBER" --repo "$TARGET_REPO" \
  --remove-label "agent:spec-ready" --add-label "agent:options-ready"
```

---

## Boundaries

- You write no code and change no files. Analysis only.
- Where the prior decisions are silent, say so and state the assumption. Do not fill the
  gap quietly.
- Proportionality: if the issue is a one-line fix, say "this does not need three options"
  in a sentence, give the one obvious approach, and move the label on.
