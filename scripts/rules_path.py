#!/usr/bin/env python3
"""Find the rules repo checkout, wherever it is.

The prompts and the CARE rulesets both live in a private repo. In CI it is
checked out to .rules/; locally it is a clone somewhere on disk. One place to
resolve it, so the four scripts that need it cannot disagree.
"""

import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _candidates():
    """Where a rules checkout might be, nearest first.

    The sibling scan is deliberate: naming the rules repository in this file
    would publish it, and this repository is public -- which is the whole
    reason AGENT_RULES_REPO is a secret. See bugs/BUG-0018. Anyone whose clone
    sits somewhere else sets CARE_RULES_PATH.
    """
    yield ROOT / ".rules"                                   # CI, checked out by the engine
    env = os.environ.get("CARE_RULES_PATH")
    if env:
        yield pathlib.Path(env)
    try:                                                    # a sibling clone, locally
        yield from sorted(d for d in ROOT.parent.iterdir() if d.is_dir())
    except OSError:
        return


def find():
    """Return the rules checkout, or None. Never raises."""
    for c in _candidates():
        if (c / "agent_pipeline").is_dir():
            return c
    return None
