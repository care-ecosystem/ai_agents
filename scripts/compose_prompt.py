#!/usr/bin/env python3
"""Assemble the prompt for one stage and hand it to the engine.

The prompt is three files, always in this order: the contract every stage is
bound by, how to establish context, then the stage's own instructions. Keeping
them separate means a rule that applies to all six is written once.

Emits a multi-line `text` step output and saves a run trace to RUNNER_TEMP, so
what the model was actually given is recoverable afterwards. On a public
repository that trace is a digest rather than the prompt -- see write_trace.
"""

import hashlib
import os
import pathlib
import shlex
import sys
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The prompts are the judgment and live in the private rules repo, checked out
# at run time. This repo is public -- it holds the mechanism only. Same split as
# care_ci. PROMPTS_DIR points into that checkout; the env var lets the self-test
# run against a local clone.
PROMPTS_ROOT = pathlib.Path(os.environ.get("PROMPTS_ROOT", ".rules"))
AGENTS = PROMPTS_ROOT / "agent_pipeline"

SUBST = ["TARGET_REPO", "ISSUE_NUMBER", "PR_NUMBER", "BASE_SHA", "HEAD_SHA",
         "RUN_URL", "MODEL", "VERIFY", "RULES_BASE", "RULES_FILE", "RULES_ALWAYS"]


def write_trace(tmp, text, stage):
    """Leave a record of what this run was given, without publishing it.

    A called workflow's job runs in the CALLER's repository, so this artifact
    lands there -- and artifacts follow that repository's read access. Every
    governed CARE repo is public, so writing the composed prompt here would
    publish the private stage prompts to anyone for 90 days. See BUG-0017.

    What survives redaction is enough to audit a run: the stage, the model, the
    rules commit, and a sha256 anyone with the rules repo can reproduce and
    compare. The judgment stays where it was put.
    """
    digest = hashlib.sha256(text.encode()).hexdigest()
    out = pathlib.Path(tmp, "agent-prompt.md")

    if os.environ.get("PUBLIC_RUN") != "true":
        out.write_text(text)
        return digest

    env = " ".join(f"{k}={shlex.quote(os.environ.get(k, ''))}"
                   for k in SUBST + ["DRY_RUN"])
    out.write_text("\n".join([
        "# Run trace - REDACTED",
        "",
        "This run lives in a public repository, and workflow artifacts follow a",
        "repository's read access. The composed prompt is not written here: it is",
        "the stage prompts verbatim, and those are judgment kept in a private",
        "repository. See `bugs/BUG-0017` in the control plane.",
        "",
        f"- Stage: `{stage}`",
        f"- Repository: `{os.environ.get('TARGET_REPO', '')}`",
        f"- Issue: #{os.environ.get('ISSUE_NUMBER', '')}",
        f"- Pull request: #{os.environ.get('PR_NUMBER', '0')}",
        f"- Model: `{os.environ.get('MODEL', '')}`",
        f"- Dry run: `{os.environ.get('DRY_RUN', '')}`",
        f"- Run: {os.environ.get('RUN_URL', '')}",
        f"- Prompt: {len(text)} chars, sha256 `{digest}`",
        f"- Rules commit: `{os.environ.get('RULES_SHA') or 'unknown'}`",
        "",
        "## Rebuilding the prompt this run used",
        "",
        "With access to the rules repository this is recoverable byte for byte.",
        "Check out the rules commit above, then compose the same stage -- the",
        "sha256 above is what you should get back.",
        "",
        "```",
        f"PROMPTS_ROOT=<rules-checkout> RUNNER_TEMP=/tmp STAGE={stage} \\",
        f"  {env} \\",
        "  python3 scripts/compose_prompt.py >/dev/null",
        "sha256sum /tmp/agent-prompt.md",
        "```",
        "",
    ]) + "\n")
    return digest


def main():
    stage = os.environ["STAGE"]
    d = AGENTS / stage
    if not (d / "PROMPT.md").exists():
        print(f"::error::No prompt at {d}/PROMPT.md. The prompts live in the private "
              f"rules repo; if its checkout was skipped there is nothing to run. "
              f"Check the 'Confirm the rules arrived' step above.", file=sys.stderr)
        sys.exit(1)

    parts = [
        (AGENTS / "_shared" / "contract.md").read_text(),
        (AGENTS / "_shared" / "context.md").read_text(),
        (d / "PROMPT.md").read_text(),
    ]
    text = "\n\n---\n\n".join(p.strip() for p in parts)

    # Substitute the run's facts. Done here rather than relying on the shell so
    # a missing variable shows up as an empty string in the artifact, visibly,
    # instead of as an unexpanded token the model tries to interpret.
    for key in SUBST:
        text = text.replace(f"${key}", os.environ.get(key, ""))

    verify = os.environ.get("VERIFY", "").strip()
    footer = [
        "\n\n---\n\n## This run\n",
        f"- Repository: `{os.environ.get('TARGET_REPO', '')}`",
        f"- Issue: #{os.environ.get('ISSUE_NUMBER', '')}",
    ]
    pr = os.environ.get("PR_NUMBER", "0")
    if pr and pr != "0":
        footer.append(f"- Pull request: #{pr}")
        footer.append(f"- Diff: `git diff {os.environ.get('BASE_SHA','')}..."
                      f"{os.environ.get('HEAD_SHA','')}`")
    if verify:
        footer.append(f"- Verification commands for this repo: `{verify}`")
    base = os.environ.get("RULES_BASE", "")
    rf = os.environ.get("RULES_FILE", "")
    always = [x for x in (os.environ.get("RULES_ALWAYS") or "").split(",") if x]
    if rf or always:
        want = [f".rules/{base}/{f}" for f in always + ([rf] if rf else [])]
        footer.append("- **Read these first, in this order** -- they are the CARE rules this "
                      "stage is held to, and they win over anything above:")
        footer += [f"  - `{w}`" for w in want]
        footer.append("  If `.rules/` is absent, say so once and work from this prompt alone.")
    footer.append(f"- Model: `{os.environ.get('MODEL', '')}`")
    footer.append(f"- Run: {os.environ.get('RUN_URL', '')}")

    if os.environ.get("DRY_RUN") == "true" and stage == "4-senior-dev":
        # "Post your output as normal" means a branch and a pull request for this
        # stage, which is exactly what a dry run must not do. Say so explicitly
        # rather than leaving it to be inferred.
        footer.append(
            "\n**DRY RUN — WRITE NO CODE.** Do all the thinking: read the requirement and "
            "the approved conditions, find the existing pattern, and work out what you "
            "would change. Then **post that as a comment** prefixed `**DRY RUN**`, saying "
            "which files you would touch, what you would add to each, which tests you "
            "would write, and what you are unsure about.\n\n"
            "**Create no branch. Write no file. Open no pull request. Change no label.** "
            "A dry run of this stage exists so a human can judge your plan before you are "
            "trusted to write anything. If you create a branch, the run has failed its "
            "purpose even if the code is good.")
    elif os.environ.get("DRY_RUN") == "true":
        footer.append(
            "\n**DRY RUN.** Do all the work and **post your output as a comment "
            "exactly as you normally would** -- `gh issue comment` or `gh pr "
            "comment`, as your stage says. Dry run changes one thing only: begin "
            "the comment with `**DRY RUN**` and **change no labels at all**, so "
            "the pipeline does not advance. Posting is the point of this run: a "
            "human reads your comment and decides whether your stage can be "
            "trusted with the real thing. A dry run that posts nothing has "
            "told them nothing.")

    text += "\n".join(footer) + "\n"

    # A dry-run notice at the end of a 15,000-character prompt is in the weakest
    # position it could occupy -- it has to override everything above it, and for
    # stage 4 "everything above it" is detailed instructions to open a pull
    # request. Stage 4's first dry run created nothing (good) and published
    # nothing (bad). Lead with it as well. See bugs/BUG-0014.
    if os.environ.get("DRY_RUN") == "true":
        banner = (
            "> **THIS IS A DRY RUN.** Read the note at the very end of this prompt "
            "before you do anything. It changes what you are being asked to "
            "produce, and it overrides the instructions in between.\n\n---\n\n")
        text = banner + text

    digest = ""
    tmp = os.environ.get("RUNNER_TEMP")
    if tmp:
        digest = write_trace(tmp, text, stage)

    # A random delimiter: the prompt contains backticks and arbitrary markdown,
    # and a fixed one could appear in the content and truncate the output.
    delim = f"EOF_{uuid.uuid4().hex}"
    print(f"text<<{delim}")
    print(text)
    print(delim)
    # The sha256 is what ties a public run's redacted trace back to a prompt.
    print(f"::notice::Prompt for {stage}: {len(text)} chars"
          + (f", sha256 {digest}" if digest else ""), file=sys.stderr)


if __name__ == "__main__":
    main()
