#!/usr/bin/env python3
"""Read and write the pipeline state block carried in a sticky issue comment.

The block is how the pipeline knows which rework round it is on. Without it the
stage-4 / stage-6 loop has no bound, and that is the failure mode most likely to
cost real money.

The comment looks like:

    <!-- agent-state v1 {"stage": "4-senior-dev", "iteration": 1, ...} -->
    (human-readable table)

Stdlib only. Shells out to `gh`, which must be authenticated.

    state.py read  --repo O/R --issue 12
    state.py init  --repo O/R --issue 12
    state.py set   --repo O/R --issue 12 --stage 4-senior-dev --sha abc123
    state.py bump  --repo O/R --issue 12 --max-iterations 2
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone

MARKER = "<!-- agent-state v1 "
MARKER_RE = re.compile(r"<!--\s*agent-state v1\s*(\{.*?\})\s*-->", re.DOTALL)

EMPTY = {"stage": None, "iteration": 0, "last_sha": None, "history": [], "updated": None}


def gh(*args, check=True):
    """Run a gh command and return stdout."""
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.stderr.write(f"gh {' '.join(args)} failed:\n{r.stderr}\n")
        sys.exit(1)
    return r.stdout


def find_comment(repo, issue):
    """Return (comment_id, state_dict) for the state comment, or (None, None)."""
    raw = gh("api", f"repos/{repo}/issues/{issue}/comments", "--paginate")
    for c in json.loads(raw):
        m = MARKER_RE.search(c.get("body") or "")
        if m:
            try:
                return c["id"], json.loads(m.group(1))
            except json.JSONDecodeError:
                # A corrupted block is worse than none: say so rather than
                # silently resetting the iteration count to zero.
                sys.stderr.write(
                    f"::error::State block on {repo}#{issue} is not valid JSON. "
                    f"Fix or delete comment {c['id']} before the pipeline continues.\n"
                )
                sys.exit(2)
    return None, None


def render(state):
    """The comment body: machine block first, then something a human can read."""
    hist = state.get("history") or []
    rows = "\n".join(f"| {h['at']} | {h['stage']} | {h.get('iteration', 0)} |" for h in hist[-12:])
    return (
        f"{MARKER}{json.dumps(state, separators=(',', ':'))} -->\n"
        "### Pipeline state\n\n"
        f"**Stage:** `{state.get('stage') or 'not started'}` &nbsp;·&nbsp; "
        f"**Rework round:** {state.get('iteration', 0)} &nbsp;·&nbsp; "
        f"**Updated:** {state.get('updated') or '-'}\n\n"
        + ("| When | Stage | Round |\n|---|---|---|\n" + rows + "\n\n" if rows else "")
        + "_Maintained by the agent pipeline. Editing the block above will confuse it; "
        "delete the whole comment instead to reset._\n"
    )


def write(repo, issue, state, comment_id):
    state["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = render(state)
    if comment_id:
        gh("api", "--method", "PATCH", f"repos/{repo}/issues/comments/{comment_id}",
           "-f", f"body={body}")
    else:
        gh("api", "--method", "POST", f"repos/{repo}/issues/{issue}/comments",
           "-f", f"body={body}")
    return state


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["read", "init", "set", "bump"])
    p.add_argument("--repo", required=True, metavar="OWNER/REPO")
    p.add_argument("--issue", required=True, type=int)
    p.add_argument("--stage")
    p.add_argument("--sha")
    p.add_argument("--max-iterations", type=int, default=2)
    a = p.parse_args()

    cid, state = find_comment(a.repo, a.issue)
    state = state or dict(EMPTY, history=[])

    if a.action == "read":
        print(json.dumps(state))
        return

    if a.action == "init":
        if cid:
            print(json.dumps(state))
            return
        write(a.repo, a.issue, state, None)
        print(json.dumps(state))
        return

    if a.action == "set":
        if a.stage:
            state["stage"] = a.stage
        if a.sha:
            state["last_sha"] = a.sha
        state.setdefault("history", []).append({
            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "stage": a.stage or state.get("stage"),
            "iteration": state.get("iteration", 0),
        })
        write(a.repo, a.issue, state, cid)
        print(json.dumps(state))
        return

    if a.action == "bump":
        state["iteration"] = state.get("iteration", 0) + 1
        state.setdefault("history", []).append({
            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "stage": "rework",
            "iteration": state["iteration"],
        })
        write(a.repo, a.issue, state, cid)
        print(json.dumps(state))
        # Exit 3 means "cap reached". The engine turns that into agent:failed
        # rather than starting another build.
        if state["iteration"] > a.max_iterations:
            sys.stderr.write(
                f"::error::Rework cap reached on {a.repo}#{a.issue}: round "
                f"{state['iteration']} exceeds max_iterations={a.max_iterations}.\n")
            sys.exit(3)


if __name__ == "__main__":
    main()
