#!/usr/bin/env python3
"""Assemble the prompt for one stage and hand it to the engine.

The prompt is three files, always in this order: the contract every stage is
bound by, how to establish context, then the stage's own instructions. Keeping
them separate means a rule that applies to all six is written once.

Emits a multi-line `text` step output and saves a copy to RUNNER_TEMP for the
run artifact, so what the model was actually given is recoverable afterwards.
"""

import os
import pathlib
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

    tmp = os.environ.get("RUNNER_TEMP")
    if tmp:
        pathlib.Path(tmp, "agent-prompt.md").write_text(text)

    # A random delimiter: the prompt contains backticks and arbitrary markdown,
    # and a fixed one could appear in the content and truncate the output.
    delim = f"EOF_{uuid.uuid4().hex}"
    print(f"text<<{delim}")
    print(text)
    print(delim)
    print(f"::notice::Prompt for {stage}: {len(text)} chars", file=sys.stderr)


if __name__ == "__main__":
    main()
