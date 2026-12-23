#!/usr/bin/env bash
# Verify this repo will commit, push and open PRs as theshekslaw. Exit 1 on any failure.
set -uo pipefail
ok=1
pass() { echo "[OK]   $1"; }
fail() { echo "[FAIL] $1"; ok=0; }

url="$(git remote get-url origin 2>/dev/null)"
[[ "$url" == git@github.com-shek:theshekslaw/* ]] && pass "remote $url" \
  || fail "remote is '$url'; fix: git remote set-url origin git@github.com-shek:theshekslaw/machine-learnig.git"

[[ "$(git config user.name)" == "theshekslaw" ]] && pass "user.name theshekslaw" \
  || fail "user.name is '$(git config user.name)'; fix: git config --local user.name theshekslaw"
[[ "$(git config user.email)" == "116102773+theshekslaw@users.noreply.github.com" ]] && pass "user.email noreply" \
  || fail "user.email is '$(git config user.email)'; fix: git config --local user.email 116102773+theshekslaw@users.noreply.github.com"

# A global core.sshCommand (work key) would win over the github.com-shek alias; pin the shek key locally.
sshcmd="$(git config --get core.sshCommand)"
[[ -z "$sshcmd" || "$sshcmd" == *id_ed25519_shek* ]] && pass "core.sshCommand '${sshcmd:-unset}'" \
  || fail "core.sshCommand is '$sshcmd' (pushes as the wrong user); fix: git config --local core.sshCommand \"ssh -i ~/.ssh/id_ed25519_shek -o IdentitiesOnly=yes\""

ssh_out="$(ssh -T -o BatchMode=yes -o ConnectTimeout=10 git@github.com-shek 2>&1)"
[[ "$ssh_out" == *"Hi theshekslaw!"* ]] \
  && pass "ssh authenticates as theshekslaw" || fail "ssh git@github.com-shek is not theshekslaw (key ~/.ssh/id_ed25519_shek)"

# theshekslaw lives in its own gh config dir, so the user's normal gh (work account) is never touched.
export GH_CONFIG_DIR="$HOME/.config/gh-theshekslaw"
gh_user="$(gh api user --jq .login 2>/dev/null)"
if [[ "$gh_user" == "theshekslaw" ]]; then
  pass "gh (GH_CONFIG_DIR=~/.config/gh-theshekslaw) is theshekslaw"
else
  fail "gh not set up for theshekslaw; run once: GH_CONFIG_DIR=~/.config/gh-theshekslaw gh auth login --hostname github.com --git-protocol ssh --insecure-storage"
fi

branch="$(git branch --show-current)"
echo "[INFO] current branch: $branch"
[[ $ok == 1 ]] && echo "preflight passed" || { echo "preflight FAILED - do not push"; exit 1; }
