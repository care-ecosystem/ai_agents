#!/usr/bin/env python3
"""Resolve one stage's settings and emit them as GitHub Actions step outputs.

Reads config/stages.yml and config/repos.yml so the engine workflow stays free
of per-stage knowledge. Writes nothing but key=value lines on stdout.

Environment: STAGE, TARGET.
"""

import os
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
NEEDS_HISTORY = {"4-senior-dev", "5-dev-reviewer", "6-architect-reviewer"}


def die(msg):
    # A misconfigured stage must fail with a name, not run with a default.
    print(f"::error::{msg}", file=sys.stderr)
    sys.exit(1)


def main():
    stage = os.environ.get("STAGE", "")
    target = os.environ.get("TARGET", "")

    cfg = yaml.safe_load((ROOT / "config" / "stages.yml").read_text())
    if stage not in cfg["stages"]:
        die(f"Unknown stage '{stage}'. Known: {', '.join(cfg['stages'])}.")
    s = cfg["stages"][stage]
    d = cfg["defaults"]

    repos = yaml.safe_load((ROOT / "config" / "repos.yml").read_text())
    if target not in (repos.get("repos") or {}):
        die(f"{target} is not governed. Add it to config/repos.yml before it can "
            f"run agents.")
    r = {**repos["defaults"], **(repos["repos"][target] or {})}

    # Base tools are added to, never replaced, so no stage can lose the ability
    # to read the repository it is reasoning about.
    tools = list(dict.fromkeys(list(d["base_tools"]) + list(s.get("tools") or [])))

    out = {
        "tools": ",".join(tools),
        "max_turns": s.get("max_turns", d["max_turns"]),
        "timeout_minutes": s.get("timeout_minutes", d["timeout_minutes"]),
        "model": s.get("model") or d.get("model") or "",
        "needs_history": "true" if stage in NEEDS_HISTORY else "false",
        "target_kind": s["target"],
        "trigger": s["trigger"],
        "emits": ",".join(s["emits"]),
        "gate": r["gate"],
        "dry_run": "true" if r.get("dry_run") else "false",
        "max_iterations": r["max_iterations"],
        "max_diff_lines": r["max_diff_lines"],
        "rules_base": d.get("rules_base", "care_all_skills/references"),
        "rules_file": s.get("rules_file", ""),
        "rules_always": ",".join(d.get("rules_always") or []),
        "rules_repo": r.get("rules_repo") or "",
        "rules_ref": r.get("rules_ref") or "main",
        "verify": "\n".join(r.get("verify") or []).replace("\n", "; "),
    }

    for k, v in out.items():
        print(f"{k}={v}")

    print(f"::notice::{stage} on {target}: model={out['model'] or 'default'} "
          f"turns={out['max_turns']} gate={out['gate']} "
          f"dry_run={out['dry_run']}", file=sys.stderr)


if __name__ == "__main__":
    main()
