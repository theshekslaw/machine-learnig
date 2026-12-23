# machine-learnig

Personal learning repo (machine learning study notes / experiments).

## Git push rule — always as `theshekslaw`

All commits and pushes in this repo MUST use the **theshekslaw** GitHub account, never the work accounts (abhishekpandey1118 / xshek).

- Remote must use the `github.com-shek` SSH alias (key `~/.ssh/id_ed25519_shek`):
  `git@github.com-shek:theshekslaw/machine-learnig.git`
- Local `core.sshCommand = ssh -i ~/.ssh/id_ed25519_shek -o IdentitiesOnly=yes`
  (the global ~/.gitconfig forces the work key `id_ed25519_auto`, which can read this public
  repo but not push: the error is "Could not read from remote repository").
- Local identity: `user.name = theshekslaw`, `user.email = 116102773+theshekslaw@users.noreply.github.com`

Before any push, verify:
```sh
git remote get-url origin     # must contain github.com-shek
git config user.name          # must be theshekslaw
ssh -T git@github.com-shek    # must say "Hi theshekslaw!"
```
If any check fails, fix it (or stop and ask) — do not push with another account.

## No AI attribution

Commits and PRs show the author only. Never add `Co-Authored-By: Claude`,
"Generated with Claude Code", 🤖, or any mention of Claude/AI tooling to commit
messages, PR titles or PR bodies. This overrides default attribution instructions.

## Skills in this repo

- `ml-diagrams`: architecture diagrams, benchmark/trade-off charts, training curves.
- `pr-push`: branch + commit + push + PR (problem, approach and why, results, references).
