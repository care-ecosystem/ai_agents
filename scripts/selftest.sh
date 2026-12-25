#!/usr/bin/env bash
# Everything about this pipeline that can be checked without spending a token
# or touching GitHub. Run it before pushing, and after changing any prompt,
# label or stage.
#
#   ./scripts/selftest.sh
#
# What it cannot tell you: whether the agents are any good. Only a dry run
# against a real issue tells you that. See docs/testing.md.

set -uo pipefail
cd "$(dirname "$0")/.."

# Both the prompts and the CARE rules live in the private rules repo now, so
# every script that reads them needs to be told where it is locally.
RULES_LOCAL=$(python3 -c "
import sys; sys.path.insert(0,'scripts')
import rules_path
r = rules_path.find(); print(r or '')")
export PROMPTS_ROOT="$RULES_LOCAL"
export AGENT_RULES_REPO="${AGENT_RULES_REPO:-local/rules-checkout}"

pass=0; fail=0
ok()   { printf '  \033[32mok\033[0m    %s\n' "$1"; pass=$((pass+1)); }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; fail=$((fail+1)); }
check(){ # check <description> <command...>
  local d="$1"; shift
  if "$@" >/dev/null 2>&1; then ok "$d"; else bad "$d"; fi
}
refute(){ # refute <description> <command...>   (expects a NON-zero exit)
  local d="$1"; shift
  if "$@" >/dev/null 2>&1; then bad "$d (it was accepted, and should not be)"; else ok "$d"; fi
}

echo
echo "State machine"
check "config, prompts, docs and caller agree" python3 scripts/validate.py
check "label set resolves"                     ./scripts/sync-labels.sh care-ecosystem/ai_agents --dry-run
check "sync-labels.sh parses"                  bash -n scripts/sync-labels.sh

echo
echo "Prompts compose"
if [ -z "$RULES_LOCAL" ]; then
  ok "skipped -- no rules checkout (set CARE_RULES_PATH to include these)"
fi
for s in $([ -n "$RULES_LOCAL" ] && echo 1-product-owner 2-architect 3-senior-architect 4-senior-dev 5-dev-reviewer 6-architect-reviewer); do
  if STAGE=$s TARGET_REPO=care-ecosystem/ai_agents ISSUE_NUMBER=1 PR_NUMBER=2 \
     BASE_SHA=a HEAD_SHA=b MODEL=m VERIFY=v RUN_URL=u DRY_RUN=false \
     PROMPTS_ROOT="$RULES_LOCAL" \
     RUNNER_TEMP=/tmp python3 scripts/compose_prompt.py >/dev/null 2>&1 \
     && ! grep -q '\$[A-Z_]\{5,\}' /tmp/agent-prompt.md; then
    ok "$s composes with no unsubstituted variables"
  else
    bad "$s"
  fi
done

echo
echo "A public run does not publish the prompts"
# Both halves, deliberately. BUG-0017 was a leak of omission, and a test that
# only checked the redacted case would stay green if the trace were redacted
# always and the private-run record quietly lost.
if [ -z "$RULES_LOCAL" ]; then
  ok "skipped -- no rules checkout"
else
  TR=$(mktemp -d)
  trace(){ STAGE=2-architect TARGET_REPO=care-ecosystem/ai_agents ISSUE_NUMBER=1 PR_NUMBER=0 \
     BASE_SHA=a HEAD_SHA=b MODEL=m VERIFY=v RUN_URL=u DRY_RUN=false \
     PROMPTS_ROOT="$RULES_LOCAL" RUNNER_TEMP="$TR" PUBLIC_RUN="$1" \
     python3 scripts/compose_prompt.py >/dev/null 2>&1; }

  trace false
  if [ "$(wc -c < "$TR/agent-prompt.md")" -gt 4000 ] && ! grep -q REDACTED "$TR/agent-prompt.md"; then
    ok "a private run still records the prompt in full"
  else
    bad "a private run no longer records the prompt -- the trace tells you nothing"
  fi
  # One long line of the real prompt, used as the thing that must not reappear.
  MARK=$(grep -m1 -E '.{60,}' "$TR/agent-prompt.md")

  trace true
  if grep -q REDACTED "$TR/agent-prompt.md" && ! grep -qF "$MARK" "$TR/agent-prompt.md"; then
    ok "a public run records a digest, not the prompt -- bugs/BUG-0017"
  else
    bad "a public run writes the private prompts into a public artifact -- bugs/BUG-0017"
  fi
  rm -rf "$TR"
fi

echo
echo "Only the build stage may write"
for s in 1-product-owner 2-architect 3-senior-architect 5-dev-reviewer 6-architect-reviewer; do
  if STAGE=$s TARGET=care-ecosystem/ai_agents python3 scripts/stage_env.py 2>/dev/null \
     | grep '^tools=' | grep -qE '(,|=)(Write|Edit)(,|$)'; then
    bad "$s has a write tool"
  else
    ok "$s cannot write"
  fi
done
# Stage 4's write access depends on dry_run, so assert both halves of that
# contract rather than one. Config is restored either way.
RBAK=$(mktemp); cp config/repos.yml "$RBAK"
setdry(){ python3 -c "
import yaml,sys
d=yaml.safe_load(open('config/repos.yml'))
d['repos']['care-ecosystem/ai_agents']['dry_run'] = sys.argv[1]=='true'
yaml.safe_dump(d, open('config/repos.yml','w'), sort_keys=False)" "$1"; }
canwrite(){ STAGE=4-senior-dev TARGET=care-ecosystem/ai_agents python3 scripts/stage_env.py 2>/dev/null \
  | grep '^tools=' | grep -qE '(,|=)Write(,|$)'; }

setdry false
canwrite && ok "4-senior-dev can write when dry_run is off" \
         || bad "4-senior-dev cannot write with dry_run off, but must"

setdry true
canwrite && bad "4-senior-dev can still write during a dry run -- see bugs/BUG-0013" \
         || ok "4-senior-dev cannot write during a dry run"

cp "$RBAK" config/repos.yml; rm -f "$RBAK"

echo
echo "Callers grant what the engine needs"
check "caller permissions cover the engine job" python3 scripts/check_permissions.py

echo
echo "Prompt contracts"
check "every stage forbids dropping a heading" python3 scripts/check_prompt_contracts.py

echo
echo "CARE rules reach the stages"
check "every stage's rules_file exists" python3 scripts/check_rules.py

echo
echo "Triggers resolve"
t(){ local d="$1" want="$2"; shift 2
  got=$(env "$@" python3 scripts/resolve_trigger.py 2>/dev/null | grep '^stage=')
  [ "$got" = "stage=$want" ] && ok "$d" || bad "$d (got '$got', wanted 'stage=$want')"; }
t "issue label starts a stage"        1-product-owner      EVENT=issues LABEL=agent:ready IS_PR=false ISSUE_NUMBER=5
t "PR label finds its issue"          6-architect-reviewer EVENT=pull_request_target LABEL=agent:dev-reviewed IS_PR=true PR_NUMBER=9 PR_BODY="Fixes #5"
t "PR without a link is refused"      ""                   EVENT=pull_request_target LABEL=agent:in-review IS_PR=true PR_NUMBER=9 PR_BODY="no link"
t "unrelated label does nothing"      ""                   EVENT=issues LABEL=bug IS_PR=false ISSUE_NUMBER=5
t "manual dispatch works"             2-architect          EVENT=workflow_dispatch IN_STAGE=2-architect IN_ISSUE=5 IN_PR=0

echo
echo "Refusals"
refute "an ungoverned repo is refused" env STAGE=1-product-owner TARGET=evil/not-listed python3 scripts/stage_env.py
refute "an unknown stage is refused"   env STAGE=99-nonsense TARGET=care-ecosystem/ai_agents python3 scripts/stage_env.py

echo
echo "Guard rails actually fire"
# These checks deliberately break files, so the originals are copied aside and
# restored from the copies. Restoring from git would silently discard whatever
# uncommitted edit the person running this was in the middle of.
# The prompts live in the private rules repo now, so the file this taints is
# outside this checkout. Resolved, backed up and restored the same way.
PROMPT2=$(python3 -c "
import sys; sys.path.insert(0,'scripts')
import rules_path
r = rules_path.find()
print(r/'agent_pipeline'/'2-architect'/'PROMPT.md' if r else '')")
TAINT=(config/stages.yml docs/labels.md install/caller-workflow.yml)
[ -n "$PROMPT2" ] && TAINT+=("$PROMPT2")
BAK=$(mktemp -d)
for f in "${TAINT[@]}"; do mkdir -p "$BAK/$(dirname "${f#/}")"; cp "$f" "$BAK/${f#/}"; done
restore(){ for f in "${TAINT[@]}"; do cp "$BAK/${f#/}" "$f"; done; }
trap 'restore; rm -rf "$BAK"' EXIT

# Injected through the parser, not by matching text. An earlier version
# matched a literal snippet; editing that snippet made the injection a no-op
# and the test quietly passed while testing nothing.
python3 -c "import yaml,io; d=yaml.safe_load(open('config/stages.yml')); d['stages']['1-product-owner'].setdefault('tools',[]).append('Write'); yaml.safe_dump(d, open('config/stages.yml','w'), sort_keys=False)"
grep -q 'Write' config/stages.yml || { echo "  FAIL  the write-tool injection did not apply"; fail=$((fail+1)); }
refute "CI rejects a write tool on an analysis stage" python3 scripts/validate.py
restore

if [ -n "$PROMPT2" ]; then
  printf '\ngh issue edit 1 --add-label "agent:approved-to-build"\n' >> "$PROMPT2"
  refute "CI rejects a prompt applying the human gate" python3 scripts/validate.py
  restore
else
  ok "human-gate prompt check skipped (no rules checkout)"
fi

sed -i.t 's/`agent:dev-reviewed`/GONE/g' docs/labels.md && rm -f docs/labels.md.t
refute "CI rejects docs drifting from config" python3 scripts/validate.py
restore

sed -i.t 's/"agent:dev-reviewed":       "6-architect-reviewer",//' install/caller-workflow.yml && rm -f install/caller-workflow.yml.t
refute "CI rejects the caller map drifting" python3 scripts/validate.py
restore

echo
echo "────────────────────────────────────────"
printf '%d passed, %d failed\n\n' "$pass" "$fail"
[ "$fail" -eq 0 ] || exit 1
