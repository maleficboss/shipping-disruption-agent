# Team plan: building the Hormuz decision card MVP

Written 15 Dec 2026 from the design doc ("AI agent for ocean shipping disruption: research and design", 12 Dec 2026). The doc's roadmap (D13) started on 13 Dec; this plan re-times the same work to the five days left and splits it 70/20/10.

## The goal

By Sunday 20 December 2026, a live, public demo of the decision card that runs the Hormuz replay end to end:

1. Official advisories are graded and filtered to what was public at 23:59 UTC on 1 March 2026, and the alert rule fires (grade A plus an independent second source).
2. The card shows what happened, the five options side by side with fuel, cost and risk, one recommendation (hold at P2 up to 48 h, then divert to Salalah, USD 7,116,807), port checks, inputs that recompute, and sensitivity.
3. Drafted messages wait for named approvers; every action goes into a hash-chained log; only fully approved messages reach the outbox, and nothing is actually sent.
4. A change in the inputs (a new noon report, a port status, the JWLA-033 look-ahead switch) issues a fresh card version and lapses the old approvals.
5. The recommendation is scored against what carriers actually did, and every edge case in the doc has a passing test.

The deadline: the brief says the build ends on 20 December 2026 and the demo must be live at least one hour before the deadline. The exact hour isn't in our files, so this plan aims to have everything live and submitted by **18:00 WAT on Sunday 20 December**. If you learn the real deadline, move the last two rows of the schedule to fit.

## The split (70 / 20 / 10)

| Person | Share | Lane | Folders | Estimated hours |
|---|---|---|---|---|
| Usman (lead) | 70% | Card page, drafting, approvals and log, outbox, monitor and fresh card, noon reports, integration, deployment, README, demo | `model/`, `web/`, `service/`, `docs/` | about 35 |
| Dr Bright | 20% | Data in: source registry and grades, replay filter, alert rule, event extraction, ports, watcher | `pipeline/`, writes `data/out/events.json`, `ports.json`, `sources.json` | about 10 |
| justkiki | 10% | Proof: edge-case tests, evaluation against the answer key, doc and model parity | `eval/` | about 5 |

Everyone works with a coding agent. Each person's zip has a step-by-step build plan and a ready-to-paste prompt for their agent.

## Schedule (times are WAT, Lagos)

| Day | Usman | Dr Bright | justkiki | Done when |
|---|---|---|---|---|
| Tue 15 Dec (tonight) | Read this plan. Create the GitHub repo from the starter, push, invite the others, turn on Pages | Read your plan and `AGENTS.md`; send Usman your GitHub username | Same as Dr Bright | Invites sent |
| Wed 16 Dec | By 12:00: CI green and the page live on GitHub Pages. Then: page reads `data/out/*.json` with fallbacks; drafts moved into `web/drafts.js` | Clone, run setup. Registry and grader; replay filter writing `events.json` with the alert rule | Clone, run setup. Edge-case tests | Page live; `events.json` committed with 16 of 65 rows |
| Thu 17 Dec | Approval service with hash-chained SQLite log; page uses it when running locally; outbox | `ports.json` with stale flags; `sources.json`; extractor rules | Evaluation script and report; answer-key check | Approve and reject write to the log; `ports.json` committed |
| Fri 18 Dec | Monitor and fresh card; noon report parser; deadline handling; print view. **Feature freeze 18:00** | Watcher dry run (read only) on live pages; fixes from Usman's integration | Parity test (doc numbers and ports); full click-through on the live page, findings to Usman | A change issues a new card version; all tests green at the freeze |
| Sat 19 Dec | README, tool choice, final deploy; rehearse the demo twice; record the video if one is needed | Fixes only; be on call during rehearsal | Fixes only; play an approver in the rehearsal | Demo rehearsed twice |
| Sun 20 Dec | Final checks, demo live and submitted by 18:00 | Standby | Standby | Submitted |

Daily check-in at 21:00 WAT in the group chat, three lines each: done today, next, blocked by.

## If we fall behind, cut in this order

1. Dr Bright's live watcher (the replay runs from the CSVs without it).
2. Usman's noon report parser (the inputs panel already sets position, speed and fuel by hand).
3. Usman's monitor as a separate process (the page already supersedes the card and lapses approvals when inputs change).
4. The SQLite approval service (the page's in-browser log stays; say so in the README).

Never cut: the golden test, the replay filter, the alert rule, the approval gate, the edge-case tests, the evaluation against the answer key, or the README.

## Rules everyone follows

The full rulebook for people and agents is `AGENTS.md`. The short version:

- **Authorship.** Every commit is authored by one of us, under our own name and GitHub email. No coding agent is ever a co-author, author or contributor: no `Co-Authored-By` trailers, no "Generated with" lines, no AI names in credits or metadata. The repo's hooks strip and block these and CI fails if any get through. Never bypass the hooks.
- **Lanes.** Change only your own folders. Need something elsewhere? Add a row to `docs/CHANGE_REQUESTS.md` and tell the owner.
- **The model is frozen.** `model/card_model.js` is the one source of every number. Import it; never copy or change its formulas. Only Usman changes it, with a new version, golden file, hash and doc update.
- **Interfaces.** Files passed between lanes follow `docs/INTERFACES.md` exactly.
- **Replay and sources.** Decision time 23:59 UTC on 1 March 2026; only `first_public` on or before 1 March and `replay_use` = `input`. Only grade A alerts, with a second independent source. No invented numbers: source and date, or "assumed".
- **Nothing is sent.** Approvals gate everything; the MVP only writes to an outbox folder.
- **Free tiers only, no secrets.** No paid APIs, no API keys, no language model calls, nothing secret in the repo.
- **Git.** `sh scripts/test_all.sh` before every commit. `git pull --rebase`, test again, then `git push` to `main`. Small commits named by folder: `pipeline: add replay filter`.

## Setting up your machine (everyone, once)

1. Install Git, Node 18 or later and Python 3.10 or later. On Windows, use Git Bash for the commands below.
2. Set your own identity (use the private email GitHub shows under Settings, Emails, "Keep my email addresses private"):
   `git config --global user.name "Your Name"` and `git config --global user.email "ID+username@users.noreply.github.com"`
3. Accept Usman's invite, then `git clone https://github.com/<owner>/shipping-disruption-agent.git` and `cd shipping-disruption-agent`.
4. `sh scripts/setup.sh`: turns on the hooks and runs the golden test. You should see "7 tests passed".
5. If you use Claude Code, `.claude/settings.json` already turns its commit and PR attribution off for this repo. Other agents read `AGENTS.md`.

## What we submit

- The public repo with the final README: what the agent does, how it is built (components, data flow, free-tier choices), how to run it, test results, the evaluation against carriers, limits and open risks.
- The live demo link (GitHub Pages), linked from the README and the design doc.
- The design doc (already written) with its work log.
- A short demo video only if the hackathon asks for one (keep it to the length they set).
