#!/usr/bin/env python3
"""Decide whether this stage may run, before any model is called.

Every brake lives here rather than in a prompt, because a prompt is a request
and this is a control. In particular the human gate is verified against the
issue's timeline: the engine checks who actually applied the build label, so
the gate holds even if a prompt is ignored or subverted.

Emits GitHub Actions step outputs on stdout: run, reason, base_sha, head_sha.
Environment: GH_TOKEN, TARGET, ISSUE, PR, STAGE, MAX_ITER, MAX_DIFF.
"""

import json
import os
import pathlib
import subprocess
import sys

HALT = "agent:halt"
FAILED = "agent:failed"
HUMAN_GATE = "agent:approved-to-build"
REWORK = "agent:changes-requested"

# Accounts that are this pipeline, not a person. A label applied by one of
# these never counts as human approval.
BOT_SUFFIXES = ("[bot]",)
BOT_TYPES = {"Bot"}


def gh_json(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"::warning::gh {' '.join(args)} failed: {r.stderr.strip()}", file=sys.stderr)
        return None
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def labels_of(repo, kind, number):
    data = gh_json("api", f"repos/{repo}/issues/{number}") or {}
    return {l["name"] for l in data.get("labels", [])}


def gate_was_human(repo, issue):
    """Who applied the build gate? Returns (ok, actor, actor_type)."""
    events = gh_json("api", f"repos/{repo}/issues/{issue}/timeline",
                     "--paginate", "-H", "Accept: application/vnd.github+json") or []
    actor = None
    for e in events:
        if e.get("event") == "labeled" and (e.get("label") or {}).get("name") == HUMAN_GATE:
            actor = e.get("actor") or {}
    if actor is None:
        return False, None, None
    login, atype = actor.get("login", "?"), actor.get("type", "?")
    is_bot = atype in BOT_TYPES or login.endswith(BOT_SUFFIXES)
    return (not is_bot), login, atype


def diff_size(base, head):
    r = subprocess.run(["git", "diff", "--numstat", f"{base}...{head}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None
    total = 0
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            for p in parts[:2]:
                if p.isdigit():
                    total += int(p)
    return total


def emit(out):
    for k, v in out.items():
        print(f"{k}={v}")
    tmp = os.environ.get("RUNNER_TEMP")
    if tmp:
        pathlib.Path(tmp, "agent-guard.json").write_text(json.dumps(out, indent=2))


def stop(reason):
    print(f"::notice::{reason}", file=sys.stderr)
    emit({"run": "false", "reason": reason, "base_sha": "", "head_sha": ""})
    sys.exit(0)


def main():
    repo = os.environ["TARGET"]
    issue = os.environ["ISSUE"]
    pr = os.environ.get("PR", "0")
    stage = os.environ["STAGE"]
    max_iter = int(os.environ.get("MAX_ITER", "2"))
    max_diff = int(os.environ.get("MAX_DIFF", "2000"))

    issue_labels = labels_of(repo, "issue", issue)
    pr_labels = labels_of(repo, "pr", pr) if pr and pr != "0" else set()
    present = issue_labels | pr_labels

    # 1. The kill switch.
    if HALT in present:
        stop(f"{HALT} is present. Remove it to let the pipeline continue.")

    # 2. Already given up on.
    if FAILED in present:
        stop(f"{FAILED} is present. A human needs to look before anything else runs.")

    # 3. The human gate, verified against the timeline rather than trusted.
    if stage == "4-senior-dev" and REWORK not in pr_labels:
        ok, who, kind = gate_was_human(repo, issue)
        if who is None:
            stop(f"No {HUMAN_GATE} event found on the timeline. The build stage "
                 f"only runs after a person applies it.")
        if not ok:
            # This is the invariant failing, not a routine skip. Say so loudly.
            print(f"::error::{HUMAN_GATE} on {repo}#{issue} was applied by "
                  f"'{who}' (type {kind}), not a person. Refusing to build. "
                  f"This should not be possible -- check which account the "
                  f"agents run as and review the prompts.", file=sys.stderr)
            stop(f"Build gate was applied by a non-human account ({who}).")
        print(f"::notice::Build gate approved by {who}.", file=sys.stderr)

    # 4. The rework cap.
    if stage == "4-senior-dev" and REWORK in pr_labels:
        r = subprocess.run(
            ["python3", str(pathlib.Path(__file__).with_name("state.py")), "bump",
             "--repo", repo, "--issue", str(issue), "--max-iterations", str(max_iter)],
            capture_output=True, text=True)
        if r.returncode == 3:
            subprocess.run(["gh", "issue", "edit", str(issue), "--repo", repo,
                            "--add-label", FAILED, "--add-label", HALT], check=False)
            subprocess.run(
                ["gh", "issue", "comment", str(issue), "--repo", repo, "--body",
                 f"**Pipeline stopped.** This issue has been through {max_iter} rework "
                 f"rounds without both review stages signing off, so the agents have "
                 f"stopped rather than keep going.\n\nThe branch and pull request are "
                 f"left as they are. Read the review findings and decide whether to "
                 f"finish it by hand or change the approach.\n\nTo restart: remove "
                 f"`{FAILED}` and `{HALT}`, then re-apply `{REWORK}` to the pull "
                 f"request."], check=False)
            stop(f"Rework cap of {max_iter} reached. Handed to a human.")

    # 5. Size gate for the stages that read a diff.
    base = head = ""
    if pr and pr != "0":
        prd = gh_json("api", f"repos/{repo}/pulls/{pr}") or {}
        base = (prd.get("base") or {}).get("sha", "")
        head = (prd.get("head") or {}).get("sha", "")
        if base and head and stage in {"5-dev-reviewer", "6-architect-reviewer"}:
            n = diff_size(base, head)
            if n is None:
                print("::warning::Could not measure the diff; running anyway.", file=sys.stderr)
            elif n > max_diff:
                stop(f"Diff is {n} lines, over the limit of {max_diff}. "
                     f"A review this size is theatre -- split the pull request.")
            else:
                print(f"::notice::Reviewing {n} changed lines.", file=sys.stderr)

    # Baseline for the silent-stage check. A stage that finishes without
    # publishing anything is the one failure every other signal calls success:
    # no error, no budget breach, no denied tool -- and no output.
    n_issue = len(gh_json("api", f"repos/{repo}/issues/{issue}/comments",
                          "--paginate") or [])
    n_pr = 0
    if pr and pr != "0":
        n_pr = len(gh_json("api", f"repos/{repo}/issues/{pr}/comments",
                           "--paginate") or [])

    emit({"run": "true", "reason": "ok", "base_sha": base, "head_sha": head,
          "comments_before": n_issue + n_pr})


if __name__ == "__main__":
    main()
