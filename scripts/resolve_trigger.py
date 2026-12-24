#!/usr/bin/env python3
"""Map a label event (or a manual dispatch) to a stage, an issue and a PR.

Reads config/stages.yml, so the label-to-stage mapping has one definition
rather than a copy inside a workflow file.

Emits GitHub Actions step outputs: stage, issue, pr.
"""

import os
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"(?:closes|fixes|resolves)\s+#(\d+)", re.I)


def mapping():
    cfg = yaml.safe_load((ROOT / "config" / "stages.yml").read_text())
    m = {}
    for key, s in cfg["stages"].items():
        m[s["trigger"]] = key
        for extra in s.get("also_trigger") or []:
            m[extra["label"]] = key
    return m


def out(stage, issue, pr):
    print(f"stage={stage}")
    print(f"issue={issue or 0}")
    print(f"pr={pr or 0}")
    sys.exit(0)


def main():
    if os.environ.get("EVENT") == "workflow_dispatch":
        stage = (os.environ.get("IN_STAGE") or "").strip()
        issue = (os.environ.get("IN_ISSUE") or "0").strip()
        pr = (os.environ.get("IN_PR") or "0").strip()
        print(f"::notice::Manual dispatch: {stage} on issue #{issue}", file=sys.stderr)
        out(stage, issue, pr)

    label = os.environ.get("LABEL", "")
    stage = mapping().get(label, "")
    if not stage:
        print(f"::notice::'{label}' does not start a stage.", file=sys.stderr)
        out("", 0, 0)

    if os.environ.get("IS_PR") == "true":
        # Pipeline state lives on the issue, so a pull-request stage must find it.
        m = LINK_RE.search(os.environ.get("PR_BODY") or "")
        if not m:
            print("::error::This pull request has no 'Closes #N' line, so the "
                  "pipeline cannot find the issue holding its state. Add one to "
                  "the description and re-apply the label.", file=sys.stderr)
            out("", 0, 0)
        out(stage, m.group(1), os.environ.get("PR_NUMBER") or "0")

    out(stage, os.environ.get("ISSUE_NUMBER") or "0", 0)


if __name__ == "__main__":
    main()
