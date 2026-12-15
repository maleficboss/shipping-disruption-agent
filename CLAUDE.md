# Claude Code instructions

Read and follow `AGENTS.md` in full. It is the single rulebook for this repo.

The most important rule: you are never a co-author, author or contributor. Do not add a `Co-Authored-By` trailer, a "Generated with Claude Code" line or any other Claude or Anthropic attribution to commits, pull requests, code, docs or metadata. `.claude/settings.json` turns Claude Code's own attribution off (`attribution.commit` and `attribution.pr` set to empty strings); the git hooks and CI remove or reject anything that gets through. Never bypass the hooks.

Stay in the lane of the person you are working for (table in `AGENTS.md`, section 3). Explain each step in plain words before and after you do it.
