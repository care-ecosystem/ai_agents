#!/usr/bin/env python3
"""Check every caller grants at least what the engine's job asks for.

A called workflow's GITHUB_TOKEN permissions are capped by its caller's. Ask
for more than the caller granted and the run dies at startup: no job, no log,
no annotation, and `actionlint` will not catch it because each file is valid
on its own. It cost a real debugging session once; this makes it a test.
"""

import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
CALLERS = [".github/workflows/pipeline.yml", "install/caller-workflow.yml"]
RANK = {"none": 0, "read": 1, "write": 2}


def main():
    engine = yaml.safe_load((ROOT / ".github/workflows/agent-stage.yml").read_text())
    need = engine["jobs"]["stage"]["permissions"]

    problems = []
    for f in CALLERS:
        got = yaml.safe_load((ROOT / f).read_text()).get("permissions") or {}
        for scope, level in need.items():
            if RANK.get(got.get(scope, "none"), 0) < RANK.get(level, 0):
                problems.append(
                    f"{f}: '{scope}' is {got.get(scope, 'unset')!r} but the engine's "
                    f"job requests {level!r} -- the run will fail at startup")

    for p in problems:
        print(f"  FAIL  {p}")
    if problems:
        return 1
    print(f"  callers grant all of {sorted(need)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
