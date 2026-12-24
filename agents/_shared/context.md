# Establishing context

Before you act, find out where you are. You have no memory of previous runs and the
knowledge base may not be checked out. Everything you need is on disk or on the issue.

## 1. Read the issue and the thread

```bash
gh issue view "$ISSUE_NUMBER" --repo "$TARGET_REPO" --comments
```

The issue body is what a human wrote. The comments include every prior stage's output.
Read them in order. If a prior stage flagged an open question and it was answered in a
later comment by a human, that answer is authoritative and overrides the stage output.

## 2. Read the repository's own instructions

In the checked-out target repo, in this order, if present:

- `CLAUDE.md` or `AGENTS.md` at the root — the repo's identity, entry points, deliberate
  deviations. **Local context overrides anything in this pipeline.** A deviation documented
  there is not a finding.
- `README.md` — what the thing is.
- `CONTRIBUTING.md` — branch naming, commit format, test commands.
- `architecture/`, `adr/`, `docs/decisions*` — prior decisions. A design that contradicts an
  earlier decision without saying so is the failure the architect stages exist to prevent.

Say in your output which of these existed and which did not. "No CLAUDE.md" is information.

## 3. The CARE rules — read these before you act

If the engine checked out the rules repo it is at `.rules/`, and the files that matter are:

```
.rules/care_all_skills/references/principles.md   the ten principles, as checkable rules
.rules/care_all_skills/references/invariants.md   the ten hard invariants + severity vocabulary
.rules/care_all_skills/references/<your role>.md  named in the "This run" section below
```

**They win over anything in this prompt.** They are more specific, more current, and they carry
the detail that makes a CARE review worth reading — the slug prefixes, the permission string
shape, 403-not-404, what a plugin gets for free and what it does not.

Read them before you start, not as a reference while writing. The rules change what you look for,
so reading them afterwards is too late.

If `.rules/` does not exist, say so once and work from this prompt alone — but know that you are
then a competent generalist on a platform where most real defects are CARE-specific.

## 4. Find the existing pattern before inventing one

Nearly every repository has already solved a version of the problem in front of you. Search
for it. A change that matches the surrounding code is worth more than a better change that
does not — comment density, naming, error handling, test layout, idiom.

```bash
grep -rn "<the concept>" --include='*.py' --include='*.ts' . | head -40
```

## 5. If this is a CARE repository

The CARE fleet (`care`, `care_fe`, and the `care_*` plugins) is an EMR holding patient data.
Four things are always true there, and they are the source of most real defects:

1. **Authorization is never automatic.** Every action needs an explicit permission check.
   Denial is 403, not 404.
2. **Tenancy is never automatic.** Every query is scoped to a facility or an organization
   unless there is a stated reason it is instance-level.
3. **Internal integer `id` never leaves the API.** The external surface uses `external_id`
   (a UUID).
4. **Patient data is regulated** under India's DPDP Act. What is recorded, who may read it,
   and how long it is kept are requirements, not polish.

Beyond that, CARE judges designs against ten principles: 1 extensibility, 2 FHIR and
terminology, 3 security and access control, 4 multi-tenancy and hierarchy, 5 auditability
and history, 6 domain-driven design, 7 performance, 8 transaction and data integrity,
9 configuration over code, 10 API design patterns. Where they conflict, the order is
security and audit, then integrity, then extensibility, then standards, then performance,
then configuration. Name the principle by number when a finding violates one.

## 6. Say what you found

Open your output by stating the context you established in one or two lines: the layer you
are in, what documentation existed, and the comparison target if you are reviewing. A reader
who disagrees with your conclusion needs to see what you were looking at.
