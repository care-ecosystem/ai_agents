#!/usr/bin/env python3
"""Check every stage prompt carries the contracts that stop silent omission.

Three bugs so far -- BUG-0011, BUG-0012 and the stage-3 repeat -- were the
same shape: an agent quietly dropped or replaced part of a prescribed output
and the result still looked complete. The fix each time was a sentence in the
prompt. This makes sure every stage has that sentence, because adding it to
five of six by hand is exactly how the third one happened.
"""

import pathlib
import re
import sys

import rules_path

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROMPTS = rules_path.find()

# Any of these phrasings counts; the rule matters, not the wording.
NO_OMIT = re.compile(
    r"do not omit|every heading below appears|keep it and say why|keep it and write",
    re.I)

problems = []

if PROMPTS is None:
    print("  no rules checkout found; skipping (set CARE_RULES_PATH to check)")
    sys.exit(0)

for d in sorted((PROMPTS / "agent_pipeline").iterdir()):
    if not d.is_dir() or d.name.startswith("_"):
        continue
    prompt = d / "PROMPT.md"
    if not prompt.exists():
        problems.append(f"{d.name}: no PROMPT.md")
        continue
    text = prompt.read_text()
    if not NO_OMIT.search(text):
        problems.append(
            f"{d.name}: no no-dropped-heading contract. An agent can omit a required "
            f"section and the output still looks complete -- see bugs/BUG-0011.")

for p in problems:
    print(f"  FAIL  {p}")

if problems:
    sys.exit(1)
print("  all stages carry the no-dropped-heading contract")
