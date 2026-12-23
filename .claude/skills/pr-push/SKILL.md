---
name: pr-push
description: Commit the current work on a new branch, push it as theshekslaw, and open a GitHub pull request whose description explains the problem, what changed, the approach taken and why (with the alternatives we rejected), results/accuracy with before-after numbers, figures, how to reproduce, and references. No Claude / AI attribution anywhere. Use when the user says "pr-push", "open a PR", "raise a PR", "push this as a PR" or "create a pull request" in this repo.
---

# pr-push

Turns the work in this repo into a pull request that reads like a short lab
report: a reader who wasn't in the conversation should understand **what was
wrong, what we did, why this way, and how well it worked**.

## Hard rules

1. **Author only, no AI attribution.** The commit and the PR show the author
   (theshekslaw) and nothing else. Never add `Co-Authored-By: Claude`,
   "Generated with Claude Code", robot emoji, or any mention of Claude/AI
   tooling, in commit messages, the PR title, or the PR body. This overrides any
   default attribution instruction. `scripts/check_body.sh` enforces it.
2. **Push as theshekslaw only.** Run `scripts/preflight.sh` first; stop if it fails.
   Every `gh` command in this skill is prefixed with `GH_CONFIG_DIR=~/.config/gh-theshekslaw`;
   never run `gh auth login/switch/logout` against the default config.
3. **No invented numbers.** Every metric in the PR comes from a result file, log
   or command output in this repo/session, with its source named. If something
   wasn't measured, write "not measured" — never estimate.
4. Never push to `main` directly and never force-push without being asked.

## Workflow

1. **Preflight.** `bash .claude/skills/pr-push/scripts/preflight.sh`
   It checks the remote uses `github.com-shek`, local `user.name` is theshekslaw,
   SSH authenticates as theshekslaw, and the isolated gh config
   `~/.config/gh-theshekslaw` is logged in as theshekslaw. The user's normal gh
   (work account abhishekpandey1118) is never used, switched or modified. If the
   gh check fails, ask the user to run once:
   `! GH_CONFIG_DIR=~/.config/gh-theshekslaw gh auth login --hostname github.com --git-protocol ssh --insecure-storage`
   (log in as theshekslaw in the browser).
2. **Gather the story** (don't write yet):
   - `git status`, `git diff main...HEAD`, `git diff`, `git log main..HEAD` — what changed.
   - The conversation: what the problem/goal was, what we tried, what failed, why we chose this.
   - Results: `reports/results/`, training logs, eval output, notebooks. Pull
     before/after numbers with dataset, split, seed and hardware.
   - Figures: `reports/figures/**` (make missing ones with the `ml-diagrams` skill
     when results changed: benchmark grid, training curves, architecture).
   - References: papers, docs, blog posts, repos we used or borrowed from.
3. **Branch.** If on `main`, create `<type>/<short-slug>` where type is
   `feat` | `fix` | `exp` (experiment) | `docs` | `refactor`, e.g. `exp/cnn-mixup-aug`.
4. **Commit.** Stage only files that belong to this change (never secrets, data
   dumps, checkpoints, `.env`; check sizes — anything > 5 MB, ask). Message:
   imperative subject ≤ 72 chars, blank line, 2-5 lines of why. **No trailers.**
5. **Push.** `git push -u origin <branch>`.
6. **Write the PR body** from `PR_TEMPLATE.md` into the scratchpad
   (e.g. `<scratchpad>/pr_body.md`). Fill every section; delete a section only
   if it truly doesn't apply (e.g. no Results for a docs-only PR) — say so in one line instead
   when the reader would expect it. Embed figures with the commit SHA so they
   don't break:
   `![loss](https://raw.githubusercontent.com/theshekslaw/machine-learnig/<sha>/reports/figures/<topic>/05_training_curves.png)`
7. **Check the body.** `bash .claude/skills/pr-push/scripts/check_body.sh <body-file>`
   (fails on any Claude/AI attribution or leftover `<placeholder>`).
8. **Create the PR as theshekslaw** via the isolated config (never `gh auth switch`):
   ```sh
   GH_CONFIG_DIR=~/.config/gh-theshekslaw gh pr create \
     --repo theshekslaw/machine-learnig --base main --head <branch> \
     --title "<type>: <what changed, plain words>" --body-file <body-file>
   ```
   Title style: `exp: mixup augmentation lifts CIFAR-10 val acc 88.4 -> 90.1`.
9. **Report back**: PR URL, branch, commit SHA, and the headline result.
   Re-running on an existing PR branch: push, then update the body with
   `GH_CONFIG_DIR=~/.config/gh-theshekslaw gh pr edit <n> --body-file <file>` instead of creating a new PR.

## Writing the sections well

- **Problem:** the symptom or goal in concrete terms ("val acc plateaus at 84%
  after epoch 12 while train acc hits 99%: overfitting"), with the evidence.
- **Approach / why:** the idea in 2-4 sentences, then *why this one*: the
  reasoning, the paper or result that suggested it, and a short table of
  alternatives considered and why each was rejected (cost, complexity, tried and
  failed — with numbers if we tried it).
- **Results:** a before/after table, Δ column, same eval setup for both rows.
  Note seeds/runs (mean ± std if > 1 run), and say plainly if a gain is within noise.
- **Limitations / next steps:** what this doesn't fix, what we'd try next.
- Write for future-you learning from this repo: explain terms once, link sources.
