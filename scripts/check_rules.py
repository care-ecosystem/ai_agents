#!/usr/bin/env python3
"""Check every stage's rules_file actually exists in the rules repo.

A stage whose rules_file names a missing file still runs -- it just silently
loses all its CARE knowledge and reverts to a generic prompt. That is the
failure this catches, and it is the kind a rename causes.

Looks for the rules repo in order: .rules/ (as CI lays it out), then the local
checkout named by CARE_RULES_PATH, then the usual place on this machine. If
none is present it says so and passes, because CI has no checkout at lint time.
"""

import os
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
CANDIDATES = [
    ROOT / ".rules",
    pathlib.Path(os.environ["CARE_RULES_PATH"]) if os.environ.get("CARE_RULES_PATH") else None,
    pathlib.Path.home() / "Office/Work/repo/OtherExplorations/my_skills",
]


def main():
    cfg = yaml.safe_load((ROOT / "config" / "stages.yml").read_text())
    base = cfg["defaults"].get("rules_base", "")
    always = cfg["defaults"].get("rules_always") or []

    rules_root = next((c for c in CANDIDATES if c and (c / base).is_dir()), None)
    if rules_root is None:
        print("  no rules checkout found; skipping (set CARE_RULES_PATH to check)")
        return 0

    wanted = {f: "every stage" for f in always}
    for key, s in cfg["stages"].items():
        rf = s.get("rules_file")
        if not rf:
            print(f"  FAIL  {key}: no rules_file, so it would run with no CARE rules")
            return 1
        wanted.setdefault(rf, key)

    missing = [(f, who) for f, who in wanted.items() if not (rules_root / base / f).is_file()]
    for f, who in missing:
        print(f"  FAIL  {base}/{f} does not exist in {rules_root} (needed by {who})")
    if missing:
        return 1

    print(f"  {len(wanted)} rule files present in {rules_root.name}/{base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
