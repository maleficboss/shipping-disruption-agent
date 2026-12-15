#!/bin/sh
# Fails if any commit in the history names an AI tool as author, committer or co-author,
# or carries a "Generated with ..." line. CI runs this on every push.
ai='(claude|anthropic|openai|chatgpt|gpt-[0-9]|codex|copilot|cursor|gemini|devin|aider|windsurf|codeium)'
hits="$(git log --format='%H%nAUTHOR %an <%ae>%nCOMMITTER %cn <%ce>%n%B' | grep -i -E "^(AUTHOR|COMMITTER) .*${ai}|^[[:space:]]*co-authored-by:.*${ai}|generated (with|by) .*${ai}" || true)"
if [ -n "$hits" ]; then
  echo "AI attribution found in commit history:" >&2
  echo "$hits" >&2
  echo "Fix: reword those commits without the AI lines (ask the repo owner before rewriting history)." >&2
  exit 1
fi
echo "Attribution check passed: no AI authors, co-authors or 'Generated with' lines."
