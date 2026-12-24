# Defects found in `care-learnings`

Found while consolidating the CARE rulesets on 2026-12-24. **Not fixed** — that is a different
repo and was out of scope. Recorded here so they are not lost, and so it is clear why the
rulesets cite some files and deliberately avoid others.

None of this material was carried into `care_all_skills/references/`.

---

## The corpus has two provenance tiers, and they are not marked

**Audited** — each states what was read, when, and against which repo or commit:
`_cross-cutting/plugin-capabilities.md` · `_cross-cutting/care-fe-plugin-identifiers.md` ·
`_cross-cutting/plugin-testing-landscape.md` · `care-plugin-review/references/plugin-contract.md` ·
`care-plugin-review/references/principles-checklist.md` · `care_all_skills/references/invariants.md` ·
`architecture/decisions.md`.

**Unaudited** — generic tutorial or template content with no provenance, placeholder fields like
`[Project Name]`, and in places internally inconsistent: `reviews/*CHECKLIST.md` (all three) ·
`_cross-cutting/backend-plugin-skill.md` · `_cross-cutting/id-and-external-id.md` ·
`_cross-cutting/batch-requests.md`.

A reader cannot currently tell which tier a file is in. That is the underlying problem; the five
below are symptoms.

---

## 1. A stale rule that will actively mislead — frontend singletons

`reviews/FRONTEND_INTEGRATION_CHECKLIST.md` lists **`raviger`** among the federation shared
singletons a frontend plugin must declare.

The ADR dated **2026-11-26** in `architecture/decisions.md` records raviger as **replaced by
TanStack Router** on `care_fe@develop`, and notes the failure is silent: a `*_fe` plug that keeps
raviger still compiles and renders, bundles its own router, never sees host navigations, and
breaks back-navigation with no error.

Anyone building a 3.1 plugin from that checklist will follow it into exactly that bug.
**Highest-value fix of the five.**

## 2. Two files in one directory contradict each other

`_cross-cutting/batch-requests.md` opens with:

> "'Super requests' do not exist in the Care codebase. This term is not used anywhere in the system."

`_cross-cutting/super-batch-request.md`, beside it, documents `care_super_batch_be` as a real
plugin at `github.com/ohcnetwork/care_super_batch_be`, registered through `plug_config.py` and
exposing `POST /api/super_batch_request/`.

One of them is wrong, or the first was true of core only and went stale when the plugin was built.

**Related naming hazard worth a note either way:** core uses
`MAX_REQUESTS_PER_BATCH_REQUEST` and the plugin uses
`SUPER_BATCH_REQUEST_MAX_REQUESTS_PER_BATCH_REQUEST`. Both default to 20 and both describe "max
batch size", so they are easy to confuse and easy to set on the wrong one.

## 3. A code sample that cannot work as written

`_cross-cutting/id-and-external-id.md`:

```python
mapping["id"] = obj.external_id  # UUID becomes "id" in API
mapping.pop("id", None)          # Remove if accidentally included
```

The second line deletes what the first just set. As written this always strips the id.

The **rule** is fine and independently confirmed by `plugin-contract.md` and `invariants.md` —
`external_id` surfaces to clients as `id`. Only the sample is broken. But it is the sample people
copy.

## 4. Specific numbers with no source

The three `reviews/*CHECKLIST.md` files state values as though they were CARE configuration:
access-token expiry of 10 minutes, 1000 requests/hour per user, 30-minute session timeout.

None cites anything in `care/config/settings/`. They read as sensible defaults from a generic
security template. Either verify them against the real settings or mark them as suggested
defaults — as they stand, someone will quote one in a review as a CARE fact.

## 5. The ADR template does not match any ADR

`architecture/decisions.md` states its format as **Status / Context / Decision / Consequences /
Alternatives Considered**.

All four ADRs in the file also use `Repos`, `Full design`, `Blocked on`, `Fulfils`, and split
Consequences into **Easier** and **Harder**.

The richer form is better and is what people actually write. Update the stated template to match
practice rather than the other way round. (`care_all_skills/references/architect.md` now documents
the richer form, so the two currently disagree.)

---

## Suggested order

1. **#1** — it is the only one that will cause a real bug in new work, and it is a one-line edit
   plus a pointer to the ADR.
2. **#5** — trivial, and it makes every future ADR consistent.
3. **#2** — needs someone to establish which claim is true before editing either file.
4. **#3** — fix or delete the sample.
5. **#4** — needs someone to read `care/config/settings/` and either confirm or strike the numbers.

And the one worth more than all five: **mark provenance on every file.** The audited ones already
say what they checked and when. If the others carried "unverified — generic template" at the top,
none of the above would have been able to mislead anyone in the first place.
