#!/usr/bin/env bash
# Create or update the pipeline's labels on a repository.
#
# The label set is derived from config/stages.yml, so there is one source of
# truth: add a stage there and the labels follow. Existing labels are updated,
# never deleted - this script only ever adds colour and description.
#
#   ./scripts/sync-labels.sh owner/repo [--dry-run]
#
# Requires: gh (authenticated with repo scope), python3.

set -euo pipefail

REPO="${1:-}"
DRY="${2:-}"

if [ -z "$REPO" ]; then
  echo "usage: $0 owner/repo [--dry-run]" >&2
  exit 64
fi

cd "$(dirname "$0")/.."

# A dry run must work offline and before the repo exists, so this check is
# skipped there - it is the first thing you want to run while setting up.
if [ "$DRY" != "--dry-run" ] && ! gh repo view "$REPO" >/dev/null 2>&1; then
  echo "::error::Cannot see $REPO. Check the name and that gh is authenticated." >&2
  exit 1
fi

# Emit "name<TAB>colour<TAB>description" per label, derived from the stage config.
labels() {
  python3 - "$@" <<'PY'
import yaml

cfg = yaml.safe_load(open("config/stages.yml"))
stages = cfg["stages"]
control = cfg.get("control_labels", {}) or {}

# Stage triggers and exits. Colour carries meaning: blue = the pipeline is
# working, green = it is waiting on a human, red = stopped.
WAITING = {"agent:arch-recommended", "agent:signed-off", "agent:needs-clarity",
           "agent:approved-to-build"}

seen = {}
for key, s in stages.items():
    t = s["trigger"]
    seen.setdefault(t, f"Fires stage {key} ({s['title']}).")
    for extra in s.get("also_trigger") or []:
        seen.setdefault(extra["label"], f"Fires stage {key} ({s['title']}) as rework.")
    for e in s["emits"]:
        seen.setdefault(e, f"Emitted by stage {key} ({s['title']}).")

# The human gate is not emitted by any stage, so name it explicitly.
seen["agent:approved-to-build"] = (
    "HUMAN ONLY. Releases the developer stage. No agent may apply this.")

for name, meta in control.items():
    seen[name] = meta.get("description", seen.get(name, ""))

for name, desc in sorted(seen.items()):
    colour = (control.get(name) or {}).get("colour")
    if not colour:
        colour = "0e8a16" if name in WAITING else "1d76db"
    print(f"{name}\t{colour}\t{desc}")
PY
}

echo "Syncing pipeline labels to $REPO"
created=0; updated=0

while IFS=$'\t' read -r name colour desc; do
  [ -z "$name" ] && continue
  if [ "$DRY" = "--dry-run" ]; then
    printf '  would sync  %-28s #%s  %s\n' "$name" "$colour" "$desc"
    continue
  fi
  if gh label create "$name" --repo "$REPO" --color "$colour" --description "$desc" >/dev/null 2>&1; then
    printf '  created     %-28s #%s\n' "$name" "$colour"
    created=$((created+1))
  elif gh label edit "$name" --repo "$REPO" --color "$colour" --description "$desc" >/dev/null 2>&1; then
    printf '  updated     %-28s #%s\n' "$name" "$colour"
    updated=$((updated+1))
  else
    echo "::warning::Could not sync label '$name' on $REPO." >&2
  fi
done < <(labels)

[ "$DRY" = "--dry-run" ] && exit 0

echo
echo "$created created, $updated updated."
echo
echo "Next: commit install/caller-workflow.yml into $REPO, add it to config/repos.yml,"
echo "then open an issue and add agent:ready."
