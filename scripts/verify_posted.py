#!/usr/bin/env python3
"""Fail the stage if it published nothing.

A stage can finish with every success signal intact -- no error, no turn-budget
breach, no denied tool -- and still have produced nothing a person can read,
because the agent wrote its output as its final message instead of posting it.
That message is discarded unless `track_progress` is on, and it cannot be on
for manual runs. See bugs/BUG-0008.

Nothing else detects this. The transition check only looks at labels, and it is
skipped in dry run, which is precisely the mode where output is the only point.

Environment: GH_TOKEN, TARGET, ISSUE, PR, STAGE, BEFORE.
"""

import json
import os
import subprocess
import sys

FAILED = "agent:failed"


def gh_json(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def count(repo, number):
    return len(gh_json("api", f"repos/{repo}/issues/{number}/comments", "--paginate") or [])


def main():
    repo = os.environ["TARGET"]
    issue = os.environ["ISSUE"]
    pr = os.environ.get("PR", "0")
    stage = os.environ["STAGE"]
    before = int(os.environ.get("BEFORE") or 0)

    after = count(repo, issue) + (count(repo, pr) if pr and pr != "0" else 0)

    if after > before:
        print(f"::notice::{stage} published {after - before} comment(s).")
        return 0

    print(f"::error::{stage} finished but published nothing. The agent most likely "
          f"wrote its output as its reply instead of posting it -- a reply is "
          f"discarded, so the work and the cost are gone.")
    print(f"::error::Comment count on #{issue} is unchanged at {before}.")
    print("::error::Fix the stage prompt so it posts with "
          "`gh issue comment --body-file`, not as its final message. See bugs/BUG-0008.")

    subprocess.run(["gh", "issue", "edit", str(issue), "--repo", repo,
                    "--add-label", FAILED], check=False)
    return 1


if __name__ == "__main__":
    sys.exit(main())
