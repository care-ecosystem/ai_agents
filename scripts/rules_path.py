#!/usr/bin/env python3
"""Find the rules repo checkout, wherever it is.

The prompts and the CARE rulesets both live in a private repo. In CI it is
checked out to .rules/; locally it is a clone somewhere on disk. One place to
resolve it, so the four scripts that need it cannot disagree.
"""

import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def find():
    """Return the rules checkout, or None. Never raises."""
    for c in [
        ROOT / ".rules",
        pathlib.Path(os.environ["CARE_RULES_PATH"]) if os.environ.get("CARE_RULES_PATH") else None,
        pathlib.Path.home() / "Office/Work/repo/OtherExplorations/my_skills",
    ]:
        if c and (c / "agent_pipeline").is_dir():
            return c
    return None
