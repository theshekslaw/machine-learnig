#!/usr/bin/env bash
# Fail if a PR body / commit message file mentions Claude/AI tooling or still has template placeholders.
#   check_body.sh pr_body.md [commit_msg.txt ...]
set -uo pipefail
bad=0
for f in "$@"; do
  # repo paths like CLAUDE.md / .claude/skills are fine; attribution is not
  if sed -E 's#CLAUDE\.md|\.claude/[^ )]*##g' "$f" | grep -nEi 'claude|anthropic|generated with|co-authored-by|🤖|\bAI[- ]generated|copilot|chatgpt'; then
    echo "[FAIL] $f: remove AI attribution lines above"; bad=1
  fi
  if grep -nE '<[a-z][a-z /-]*>|^\|  \|  \|' "$f" | grep -v '<!--'; then
    echo "[FAIL] $f: unfilled placeholder / empty table row above"; bad=1
  fi
done
[[ $bad == 0 ]] && echo "body check passed" || exit 1
