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

    # In a dry run, take away the ability to write rather than asking for
    # restraint. The prompt also says not to, but the prompt is a request and
    # this is a control -- and dry run is the mode people tune prompts in,
    # which is exactly when a prompt is least trustworthy. See bugs/BUG-0013.
    if r.get("dry_run"):
        blocked = {"Write", "Edit", "NotebookEdit"}
        removed = [t for t in tools if t in blocked or t.startswith("Bash(git")
                   or t.startswith("Bash(gh pr create")]
        if removed:
            tools = [t for t in tools if t not in removed]
            print(f"::notice::Dry run: withheld {', '.join(removed)} from {stage}. "
                  f"It can read and comment, and cannot change the repository.",
                  file=sys.stderr)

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
        # Config first, then the org variable. Never printed: Actions variables
        # are not masked and this repo's logs are public.
        "rules_repo": r.get("rules_repo") or os.environ.get("AGENT_RULES_REPO", ""),
        "rules_ref": r.get("rules_ref") or "main",
        "verify": "\n".join(r.get("verify") or []).replace("\n", "; "),
    }

    for k, v in out.items():
        print(f"{k}={v}")

    print(f"::notice::{stage} on {target}: model={out['model'] or 'default'} "
          f"turns={out['max_turns']} gate={out['gate']} "
          f"dry_run={out['dry_run']} rules={'set' if out['rules_repo'] else 'UNSET'}",
          file=sys.stderr)

    if not out["rules_repo"]:
        print("::error::No rules repo. The prompts and the CARE rules both live there, "
              "so nothing can run. Set the AGENT_RULES_REPO secret -- organisation-wide "
              "and visible to public repositories -- to owner/repo, or set rules_repo "
              "for this repo in config/repos.yml.",
              file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
