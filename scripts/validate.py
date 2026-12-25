#!/usr/bin/env python3
"""Check that the pipeline's parts still agree with each other.

Config, prompts, docs and workflows each describe the same state machine. They
drift. This catches the drift, and enforces the two invariants the design rests
on: only a human applies the build gate, and only one stage may write code.

The prompts live in a private repo, so CI runs this without them. Everything
that can be checked from config alone -- the write-tool invariant included --
runs anyway; only the checks that read PROMPT.md and SPEC.md are skipped, and
they say so. The human-gate invariant is one of those, and it is the gap: see
bugs/BUG-0019.

    python3 scripts/validate.py          # exits 1 on any failure
    python3 scripts/validate.py --list   # print the derived state machine
"""

import pathlib
import sys

import yaml

import rules_path

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROMPTS = rules_path.find()

# The two invariants. Breaking either makes the design a different design.
HUMAN_GATE = "agent:approved-to-build"
WRITE_TOOLS = {"Write", "Edit", "NotebookEdit"}
MAY_WRITE = {"4-senior-dev"}

SPEC_SECTIONS = [
    "## 1. Purpose", "## 2. Scope", "## 3. Trigger and invocation", "## 4. Inputs",
    "## 5. Procedure", "## 6. Outputs", "## 7. Quality gates", "## 8. Guardrails",
    "## 9. Evaluation plan",
]

problems, notes = [], []


def fail(msg):
    problems.append(msg)


def ok(msg):
    notes.append(msg)


def main():
    cfg = yaml.safe_load((ROOT / "config" / "stages.yml").read_text())
    stages = cfg["stages"]
    control = cfg.get("control_labels", {}) or {}
    base_tools = set(cfg["defaults"]["base_tools"])

    # --- every stage is complete and self-consistent -----------------------
    all_labels = set(control)
    if PROMPTS is None:
        ok("no rules checkout found; the checks that read PROMPT.md and SPEC.md "
           "are skipped (set CARE_RULES_PATH to include them). The invariants "
           "below come from config and still run.")

    for key, s in stages.items():
        # --- everything derivable from config, which must run everywhere ----
        # Including CI, which has no rules checkout: these are the invariants,
        # and an invariant that stops being checked where nobody is looking is
        # not an invariant. See bugs/BUG-0019.
        all_labels.add(s["trigger"])
        for extra in s.get("also_trigger") or []:
            all_labels.add(extra["label"])
        all_labels.update(s["emits"])

        # --- invariant 1: only stage 4 may write ---------------------------
        tools = base_tools | set(s.get("tools") or [])
        writers = tools & WRITE_TOOLS
        if writers and key not in MAY_WRITE:
            fail(f"{key}: granted write tools {sorted(writers)} but only "
                 f"{sorted(MAY_WRITE)} may write code")
        if key in MAY_WRITE and not writers:
            fail(f"{key}: is the build stage but has no write tool")

        # Deliberately not named "on": YAML 1.1 parses a bare `on` key as the
        # boolean True, so the value silently becomes unreadable.
        if s.get("target") not in {"issue", "pull_request"}:
            fail(f"{key}: 'target' must be issue or pull_request, got {s.get('target')!r}")

        # --- everything that needs the prompts ------------------------------
        if PROMPTS is None:
            continue
        d = PROMPTS / "agent_pipeline" / key
        if not d.is_dir():
            fail(f"{key}: no agent_pipeline/{key}/ in the rules repo")
            continue

        prompt_p, spec_p = d / "PROMPT.md", d / "SPEC.md"
        if not prompt_p.exists():
            fail(f"{key}: missing PROMPT.md")
            continue
        if not spec_p.exists():
            fail(f"{key}: missing SPEC.md")
            continue

        prompt, spec = prompt_p.read_text(), spec_p.read_text()

        for sec in SPEC_SECTIONS:
            if sec not in spec:
                fail(f"{key}/SPEC.md: missing section '{sec}'")

        # The prompt must name the labels it is driven by and emits, or the
        # agent cannot move the pipeline on.
        trigger = s["trigger"]
        if trigger not in prompt:
            fail(f"{key}/PROMPT.md: does not mention its trigger label '{trigger}'")
        for extra in s.get("also_trigger") or []:
            if extra["label"] not in prompt:
                fail(f"{key}/PROMPT.md: does not mention rework trigger '{extra['label']}'")
        for e in s["emits"]:
            if e not in prompt:
                fail(f"{key}/PROMPT.md: does not mention its exit label '{e}'")

        # --- invariant 2: no agent applies the human gate ------------------
        # Mentioning it to forbid it is fine; instructing an --add-label is not.
        for line in prompt.splitlines():
            if HUMAN_GATE in line and "--add-label" in line:
                fail(f"{key}/PROMPT.md: appears to apply the human gate "
                     f"'{HUMAN_GATE}': {line.strip()[:80]}")

    # --- the chain actually connects ---------------------------------------
    emitted = {e for s in stages.values() for e in s["emits"]}
    triggers = {s["trigger"] for s in stages.values()}
    triggers |= {x["label"] for s in stages.values() for x in (s.get("also_trigger") or [])}

    for t in triggers - emitted:
        # A trigger nobody emits must be applied by a human on purpose.
        if t not in {"agent:ready", HUMAN_GATE}:
            fail(f"label '{t}' triggers a stage but no stage emits it and it is "
                 f"not a documented human entry point")
    for e in emitted - triggers:
        if e not in control:
            fail(f"label '{e}' is emitted but nothing consumes it and it is not "
                 f"declared in control_labels (a dead end)")
        else:
            ok(f"terminal label '{e}' - waits for a human, as intended")

    if HUMAN_GATE not in triggers:
        fail(f"'{HUMAN_GATE}' triggers nothing - the human gate is disconnected")

    # --- docs agree with config --------------------------------------------
    labels_doc = ROOT / "docs" / "labels.md"
    if labels_doc.exists():
        text = labels_doc.read_text()
        for lb in sorted(all_labels):
            if lb not in text:
                fail(f"docs/labels.md: does not document '{lb}'")
    else:
        fail("docs/labels.md is missing")

    # --- workflows parse ----------------------------------------------------
    wf_dir = ROOT / ".github" / "workflows"
    for f in sorted(wf_dir.glob("*.yml")) if wf_dir.is_dir() else []:
        try:
            yaml.safe_load(f.read_text())
            ok(f"{f.relative_to(ROOT)} parses")
        except yaml.YAMLError as e:
            fail(f"{f.relative_to(ROOT)}: does not parse: {e}")

    caller = ROOT / "install" / "caller-workflow.yml"
    if caller.exists():
        text = caller.read_text()
        try:
            yaml.safe_load(text)
        except yaml.YAMLError as e:
            fail(f"install/caller-workflow.yml: does not parse: {e}")
        # The drop-in caller cannot read config/stages.yml -- it runs in another
        # repository -- so it carries a copy of the label map. Check the copy.
        for lb in sorted(triggers):
            if f'"{lb}"' not in text:
                fail(f"install/caller-workflow.yml: its STAGES map is missing "
                     f"trigger '{lb}', so that stage would never fire in a "
                     f"target repo")
        for key in stages:
            if f'"{key}"' not in text:
                fail(f"install/caller-workflow.yml: its STAGES map never maps to "
                     f"stage '{key}'")
    else:
        fail("install/caller-workflow.yml is missing")

    # --- repos.yml ----------------------------------------------------------
    repos = yaml.safe_load((ROOT / "config" / "repos.yml").read_text())
    for name, r in (repos.get("repos") or {}).items():
        if "/" not in name:
            fail(f"config/repos.yml: '{name}' is not owner/repo")
        gate = (r or {}).get("gate", repos["defaults"]["gate"])
        if gate not in {"human-gated", "auto"}:
            fail(f"config/repos.yml: {name}: gate must be human-gated or auto, got {gate!r}")
        if gate == "auto":
            ok(f"{name}: gate is 'auto' - agents may release the build stage themselves")

    # --- report -------------------------------------------------------------
    if "--list" in sys.argv:
        print("Pipeline:")
        for key, s in stages.items():
            extra = "".join(f" (+{x['label']})" for x in (s.get("also_trigger") or []))
            print(f"  {s['trigger']:<26}{extra} -> {key:<22} -> {', '.join(s['emits'])}")
        print()

    for n in notes:
        print(f"  note  {n}")
    for p in problems:
        print(f"  FAIL  {p}")

    print()
    if problems:
        print(f"{len(problems)} problem(s).")
        return 1
    print(f"{len(stages)} stages, {len(all_labels)} labels, all consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
