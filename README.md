# Shipping disruption agent: Hormuz decision card

A decision-support agent for a container line's operations centre and a ship's master. When a security event hits a ship's route, it builds a decision card (continue, hold, divert, reroute or turn back) with fuel feasibility, cost and risk for each option, one recommendation, and drafted messages that a named person must approve. Tested on a replay of the Strait of Hormuz closure at 23:59 UTC on 1 March 2026.

Worked example: hold at P2 for up to 48 hours while Salalah confirms, then divert to Salalah. Plan total USD 7,116,807.

> This README is the starting version. Usman replaces it with the submission README before the freeze (see `docs/TEAM_PLAN.md`).

## Run it

You need Node 18 or later and Python 3.10 or later.

```sh
sh scripts/setup.sh          # once after cloning (Git Bash on Windows): turns on the hooks and runs the golden test
sh scripts/test_all.sh       # every test suite
python -m http.server 8000   # from the repo root, then open http://localhost:8000/web/
```

## Layout

| Folder | What | Owner |
|---|---|---|
| `model/` | `card_model.js`, the one formula module, its golden file and tests | Usman |
| `web/` | The decision card page | Usman |
| `service/` | Approvals, hash-chained log, outbox, monitor, noon reports | Usman |
| `pipeline/` | Source grading, replay filter, ports, watcher | Dr Bright |
| `eval/` | Edge cases, answer-key evaluation, parity checks | justkiki |
| `data/context/` | Research data (read only) | |
| `data/out/` | Generated JSON the page reads | |
| `docs/` | Design doc, brief, team plan, interfaces | |

Rules for anyone (and any coding agent) working here: `AGENTS.md`.
