#!/usr/bin/env python3
"""Confirm the stage actually moved the pipeline on, and complain loudly if not.

A stage that finishes without changing a label looks, from the outside, exactly
like a stage that is still thinking. The pipeline then sits there and nobody
knows. This turns that silence into agent:failed and a comment that says what
happened.

Environment: GH_TOKEN, TARGET, ISSUE, PR, STAGE, AGENT_OUTCOME.
"""

import json
import os
import pathlib
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAILED = "agent:failed"


def gh(*args, check=False):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)


def labels(repo, number):
    r = gh("api", f"repos/{repo}/issues/{number}")
    if r.returncode != 0:
        return set()
    return {l["name"] for l in json.loads(r.stdout).get("labels", [])}


def main():
    repo = os.environ["TARGET"]
    issue = os.environ["ISSUE"]
    pr = os.environ.get("PR", "0")
    stage = os.environ["STAGE"]
    outcome = os.environ.get("AGENT_OUTCOME", "unknown")

    cfg = yaml.safe_load((ROOT / "config" / "stages.yml").read_text())
    s = cfg["stages"][stage]
    expected = set(s["emits"])

    # The exit label lands wherever the next stage listens.
    on_pr = any(x.get("target") == "pull_request" for x in [s] + list(s.get("also_trigger") or []))
    watch = pr if (pr and pr != "0" and (s["target"] == "pull_request" or on_pr)) else issue

    present = labels(repo, watch) | (labels(repo, pr) if pr and pr != "0" else set())
    landed = expected & present

    if landed:
        print(f"::notice::{stage} completed: {', '.join(sorted(landed))}")
        return 0

    # Nothing moved. Work out which of the two stories to tell.
    if outcome == "success":
        why = ("The agent finished without error but did not apply any of its exit "
               f"labels ({', '.join(sorted(expected))}). Its output, if any, is in the "
               "comment above.")
    else:
        why = (f"The agent step ended with outcome `{outcome}` -- it may have hit its "
               "turn limit, timed out, or failed to authenticate.")

    run_url = (f"{os.environ.get('GITHUB_SERVER_URL','https://github.com')}/"
               f"{os.environ.get('GITHUB_REPOSITORY','')}/actions/runs/"
               f"{os.environ.get('GITHUB_RUN_ID','')}")

    print(f"::error::{stage} did not transition. {why}", file=sys.stderr)

    gh("issue", "edit", str(issue), "--repo", repo, "--add-label", FAILED)
    gh("issue", "comment", str(issue), "--repo", repo, "--body",
       f"**Stage `{stage}` did not complete.**\n\n{why}\n\n"
       f"The pipeline has stopped here rather than appear to still be running. "
       f"Nothing was changed by this stage.\n\n"
       f"[Run log]({run_url})\n\n"
       f"To retry: remove `{FAILED}` and re-apply `{s['trigger']}`. "
       f"If it fails the same way twice, the prompt or the turn budget in "
       f"`config/stages.yml` is the thing to look at.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
