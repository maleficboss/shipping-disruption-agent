#!/bin/sh
# One-time setup after cloning. On Windows, run it in Git Bash:  sh scripts/setup.sh
# 1. Turns on the repo's git hooks (they strip AI co-author lines and block AI author identities).
# 2. Checks Node and Python are installed.
# 3. Runs the model's golden test so you know your copy works.
set -e
cd "$(dirname "$0")/.."
git config core.hooksPath .githooks
chmod +x .githooks/* scripts/*.sh 2>/dev/null || true
echo "Hooks on: $(git config core.hooksPath)"
echo "Commits will be authored as: $(git config user.name) <$(git config user.email)>"
[ -n "$(git config user.name)" ] || echo "  -> set it: git config user.name \"Your Name\"  and  git config user.email \"you@users.noreply.github.com\""
node --version >/dev/null 2>&1 || { echo "Node 18 or later is needed: https://nodejs.org"; exit 1; }
PY=python3; command -v $PY >/dev/null 2>&1 || PY=python
$PY --version
node model/test_card_model.mjs
echo "Setup done."
