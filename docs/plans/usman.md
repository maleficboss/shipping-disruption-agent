# Usman's build plan (70%): card page, approvals, monitor, integration, demo

You lead and own the most work: the repo, the card page, the drafting, the approval service and its log, the outbox, the monitor that issues fresh cards, the noon report parser, integration of the others' work, deployment, the README and the demo. About 35 hours from tonight to Sunday.

Read `docs/TEAM_PLAN.md` (the schedule) and `AGENTS.md` (the rules) first. The JSON shapes you build to are in `docs/INTERFACES.md`.

## What you are starting from

The demo artifact from the design doc already does a lot, and it is in the starter repo as `web/index.html`: the five options, the recommendation, port checks, inputs that recompute, sensitivity, drafted messages with approve, edit and reject, an in-browser approval log, the replay score, the look-ahead switch for JWLA-033, and two checks on load (the model file's hash and the golden file). It imports `model/card_model.js` unchanged. I checked on 15 Dec that it loads from its new place in the repo with both checks green and no errors.

So your job is not to build the card from scratch. It is to make the parts behind it real: data from Dr Bright's pipeline instead of built-in text, a log that lives on a server and can't be quietly changed, an outbox that only takes fully approved messages, and a monitor that issues new card versions. Then polish, document and demo it.

Four files the doc mentions were not in the demo's files and have been handled: `test_card_model.mjs` and `worked_example.mjs` are recreated in `model/` (the golden test passes and `worked_example.mjs` reproduces the golden file byte for byte); `replay_filter.py` is Dr Bright's to rebuild; `route_extension.py` is not needed because its distances are already inside `card_model.js`.

## How to work with your agent

1. Open the repo folder in your coding agent. Claude Code is the simplest: in Git Bash, `cd` into the repo and run `claude`. It reads `CLAUDE.md` and `.claude/settings.json`, which turn its commit and PR attribution off. Codex and other agents read `AGENTS.md`.
2. Paste the prompt from `AGENT_PROMPT.md` (in your zip) as the first message.
3. Give it one step at a time: "Do step U2." It explains, builds, runs the tests, shows you how to check, and waits. Check it yourself before you say "commit and push".
4. If it ever adds a co-author line or a "Generated with" line, the hook removes it; if it tries to bypass the hook, stop it.

## Tonight (Tue 15 Dec): create the repo

**U1. Create the repo, push, invite, deploy (about 1.5 h)**

Why: everyone else is waiting on the repo. Once it exists, CI runs the golden test on every push and GitHub Pages hosts the live card for free.

1. On GitHub, signed in as maleficboss: New repository, name `shipping-disruption-agent`, **Public** (GitHub Pages and Actions are free for public repositories), no README, no .gitignore, no licence. Leave it empty.
2. Unzip your pack. In Git Bash, go into `starter_repo`:
   ```sh
   cd path/to/Shipping_Capstone_Usman_70/starter_repo
   git init -b main
   git config user.name "Your Name"                                      # the name you want on commits
   git config user.email "168791852+maleficboss@users.noreply.github.com"  # your GitHub private email
   sh scripts/setup.sh                                                   # hooks on, golden test: "7 tests passed"
   git add -A
   git update-index --chmod=+x .githooks/commit-msg .githooks/pre-commit scripts/setup.sh scripts/test_all.sh scripts/check_attribution.sh
   git commit -m "Starter: model 1.0.1, research data, card page, team rules, CI"
   git remote add origin https://github.com/maleficboss/shipping-disruption-agent.git
   git push -u origin main
   ```
   What each line does: `git init` makes the folder a repository on the branch `main`; the two `config` lines make you the author of your commits; `setup.sh` switches on the repo's hooks (they strip AI co-author lines and block AI author names) and runs the golden test; `add` and `commit` record the files (`update-index --chmod=+x` marks the hooks and scripts as runnable, so they also work for anyone on a Mac or Linux); `remote add` and `push` upload them to GitHub.
3. On GitHub: Settings, Pages, Build and deployment, Source: **GitHub Actions**. Then the Actions tab: open "Deploy card page" and press "Re-run" (or "Run workflow"). The first run fails if Pages wasn't on yet; that is expected.
4. Check: the "CI" run is green, and https://maleficboss.github.io/shipping-disruption-agent/ opens the card with two green chips ("card_model.js SHA-256 matches the doc" and "Reproduces the doc's worked example exactly").
5. Settings, Collaborators, Add people: Dr Bright and justkiki by their GitHub usernames (ask them). Send each their zip.

## Wednesday 16 Dec

**U2. Page reads the pipeline's data, with fallbacks (about 3 h)**

Why: the brief wants the card to show what happened with its source grades. Today the event text is hard-coded in the model; Dr Bright's `events.json` makes it the output of the real filter and alert rule.

- On load, fetch `../data/out/events.json`, `ports.json`, `sources.json` and `fleet_state.json`. Each one is optional: if it is missing or its `schema` is wrong, keep the model's built-in values (`EVENT`, `PORTS`) and show a small grey note: "Pipeline data not loaded; showing the model's built-in summary."
- What happened: list each event with grade badge, date, label (`unconfirmed`, `lead`) and link; an alert box with the trigger and its confirmations; the `flags` in the existing "Look-ahead and weak-source flags" section.
- Ports: show each port's status text, date, grade and an amber "stale" marker beside the model's six checks. The model's gates still decide; `ports.json` only informs.
- Sources and model: a publisher-to-grade table from `sources.json`.
- Until Dr Bright's files land, test with a small hand-made `events.json` in the interface shape (delete it before committing).
- Check: the golden and hash chips stay green; with `data/out/events.json` removed, the fallback note shows; no console errors.
- Commit: `web: load events, ports and sources from data/out with fallbacks`

**U3. Drafting module (about 2 h)**

Why: the design keeps drafting as plain templates filled with the card's numbers (no language model), so every number in a message comes from the model.

- Move `drafts()`, `needsText()` and `msgStatus()` out of `web/index.html` into `web/drafts.js` (ES module, exported functions that take the card and the inputs).
- The voyage instruction always needs the CSO as well as the duty ops manager (or head of network ops), whatever the risk tier (design doc B7 and D6). Until now the page asked for the CSO only when the pick was High risk.
- Fix two faults found on 15 Dec: a role that isn't allowed to approve must not clear a rejection by clicking Approve; and the port request must count the class 1.4S boxes separately (36 boxes of classes 3, 8 and 9, plus 4 of class 1.4S), not as part of classes 3, 8 and 9.
- Add a short plain-text version of the voyage instruction for Inmarsat-C (used if VSAT is down): plain ASCII, under 600 characters (an assumed limit; say so in a comment).
- Add `web/drafts.test.mjs` (the test runner picks it up): every number in the master's instruction appears in the card output; each draft starts with the card ID; the short version is under 600 characters; the voyage instruction always lists the CSO; a refused approval leaves a rejection in place.
- Check: the page looks the same apart from the CSO on the voyage instruction and the dangerous goods line; `sh scripts/test_all.sh` passes.
- Commit: `web: move drafts into drafts.js; add Inmarsat-C short form and tests`

## Thursday 17 Dec

**U4. Approval service and hash-chained log (about 6 h)**

Why: "nothing is sent without a person approving it" is a reject-if rule in the brief, and an approval log that anyone can quietly edit proves nothing. A hash chain makes any edit or deletion detectable.

- `service/approval_log.py`: SQLite table `approvals` exactly as in INTERFACES section 6. Append only (no update or delete functions). Each row's `row_hash` = SHA-256 of the previous row's hash plus the row's fields as sorted-key JSON; the first `prev_hash` is 64 zeros. `verify()` walks the chain and returns the first broken row.
- `service/card_cli.mjs` (moved here from U6): reads inputs as JSON, prints the card JSON with `card_id` and `input_hash` built exactly as INTERFACES section 5 says (the same FNV-1a ID the page already uses), plus the roles each message needs, taken from `web/drafts.js` so the rule is written once.
- The server recomputes the card: each decision carries the card's `inputs`; the server runs `card_cli.mjs` on them, refuses if the card ID or hash doesn't match, and works out the required roles itself instead of trusting the page.
- Replay clock (moved here from U8): the server keeps a replay time that starts at 23:59 UTC on 1 March 2026 and only moves forward (`/api/clock`). The 2-hour backup rule and the deadline use it. Without it every message would be refused, because the deadline (2 March 2026) has passed in real time.
- Named approver: the page gets a name field beside the role, and the server refuses a decision with no name.
- `service/server.py`: Python standard library only (`http.server.ThreadingHTTPServer`). Serves the repo folder and the calls in INTERFACES section 6. Binds to 127.0.0.1 only. Enforces the approval rules on the server too (the page's checks can be bypassed; the server's can't): wrong role refused with the roles still needed, an edit resets that message's approvals, a rejected message can't be sent.
- Page: on load call `GET /api/health`. If it answers, every approve, edit and reject posts to `/api/decision`, the log table reads `/api/log`, and a badge shows "Log chain verified (n rows)" from `/api/log/verify`. If it doesn't answer (GitHub Pages), keep the in-browser log and show "Demo mode: the log is kept in this browser only."
- Tests in `service/tests/test_approval_log.py`: the chain verifies; changing one stored row makes `verify()` fail at that row; a role that isn't allowed is refused; a decision with no name is refused; inputs that don't match the card ID are refused; the duty ops manager alone doesn't release the voyage instruction; the head of network ops is refused before +2 h on the replay clock; an edit clears earlier approvals.
- Check: `python service/server.py`, open http://localhost:8000/web/, approve the voyage instruction as Duty ops manager and see that it still needs the CSO, approve as CSO, and see both rows with names; open the SQLite file, change a value, and `/api/log/verify` reports the broken row.
- Commit: `service: approval API with hash-chained SQLite log; page uses it when local`

**U5. Outbox (about 2 h)**

Why: the outbound gateway is the last gate. In the MVP it writes files and sends nothing.

- `service/outbox.py` and `POST /api/send`: write `service/outbox/<card_id>/<message_id>.txt` (and a `.json` with the metadata) only if every required role has approved this card version and this exact draft (same `draft_hash`), the message isn't rejected, the card isn't superseded and the deadline hasn't passed on the replay clock. The send call names the card version, because going back to earlier inputs gives an earlier card ID again. Otherwise refuse and list what is missing. Log a `sent` row with `send_result` "written to outbox (MVP sends nothing)".
- The master's acceptance or override (SOLAS V/34-1) is recorded after the voyage instruction is released: role Master, decision `master_accept` or `master_override` with a note.
- Page: a "Release to outbox" button on each message, enabled only when it is fully approved.
- Tests: release refused before approval and after an edit; allowed after full approval; approvals on an older version don't count for a newer version with the same card ID; nothing outside `service/outbox/` is written.
- Commit: `service: outbox gate and master accept or override`

## Friday 18 Dec (feature freeze at 18:00)

**U6. Monitor and fresh card (about 4 h)**

Why: the brief's edge case "the situation changes mid-diversion" must trigger a fresh card, and old approvals must not carry over.

- Uses `service/card_cli.mjs` from U4.
- `service/overrides.json` (committed, starts as `{}`): facts the ops desk records by hand from port replies and decisions, using the model's own switch names (`port_confirmed`, `salalah_full`, `reefer_confirmed_ports`, `bunker_unavailable_ports`, `fujairah_bunker_fm`, `cso_accepts_high_risk`, `extra_listed_ports`).
- `service/monitor.py` (run with `--once` or as a loop every 10 s): builds the inputs from `fleet_state.json` plus `overrides.json`, runs `card_cli.mjs`, and when `input_hash` changes writes a new version of `data/out/card_latest.json` with `supersedes` and `reason`, and logs a `superseded` row that lapses the old card's approvals.
- Page: when the service is up, poll `/api/card/latest` every 15 s; on a new version show "Card superseded by version n: reason. Approvals lapsed." and load its inputs.
- Check: run `--once`; set `{"port_confirmed": true}` in overrides; a new version appears with one step (divert to Salalah, USD 6,813,931) and the old approvals lapse. Set `{"extra_listed_ports": ["Sohar","Duqm","Salalah"]}`: no option passes and the card escalates (look-ahead banner on, since JWLA-033 is dated 3 March).
- Commit: `service: monitor issues fresh card versions; approvals lapse`

**U7. Noon report parser (about 2.5 h; the first thing to drop if Friday gets tight)**

- `service/noon_report.py`: parse `service/tests/fixtures/noon_report_sample.txt` into `data/out/fleet_state.json` (INTERFACES section 4). Positions known to the model: P1 24.50N 58.50E, P2 20.00N 62.00E, H1 21.50N 61.00E. Pick the nearest by great-circle distance; more than 30 nm from all of them (assumed limit) gives `position: null` and the card escalates. A missing field is flagged, never guessed.
- First set the sample report to the decision time (23:59 UTC on 1 March, P2, 600 t), as `scenario_brief.md` has it, and update the example in INTERFACES section 4 to match. The old 08:00 time clashed with the brief: at 14 kn the ship would have sailed 224 nm by 23:59.
- Tests: the fixture gives P2, 14 kn, 600 t, age 0 h at the decision time; a report with no ROB line is flagged.
- Commit: `service: noon report parser writes fleet_state.json`

**U8. Deadline handling (about 1.5 h)**

The card is issued at the replay's decision time, so a real-time countdown means nothing. The server's replay clock comes from U4; this step adds the control on the page: +2 h unlocks the backup approver (Head of network ops) and before that the server refuses that role with the reason; +6 h passes the decision deadline: nothing can be released, a `missed_deadline` row is logged, and the page shows "No approval by the deadline: nothing sent; ship keeps its safe position; CSO alerted." Internal alerts to approvers need no approval (design doc B7).

**U9. Print view and polish (about 2 h)**

`@media print`: hide inputs and buttons; keep the recommendation, five options, ports, messages with their approval status, and the log, on A4. Check it in the browser's print preview and on a 380 px wide phone screen.

**U10. Integration (about 3 h, spread over Wed to Fri)**

Each day: `git pull --rebase`, `python pipeline/run_all.py` once Dr Bright has it, commit any changed `data/out/` files, run `sh scripts/test_all.sh`, open the page and check it. Answer rows in `docs/CHANGE_REQUESTS.md`. When the page first reads `eval/report.json`, add that file to the site in `.github/workflows/pages.yml` (approved on 15 Dec; not before it is needed). Feature freeze at 18:00 Friday: after that, only fixes.

## Saturday 19 Dec

**U11. README for the submission (about 3 h)**

Replace the starter README with: what the agent does and for whom; the worked example's answer; the live demo link; how it works (the eleven components from design doc D1 and which are built in the MVP); a tool choice table (what, why, cost: GitHub Pages and Actions free for public repos, Python standard library and SQLite, no language model by default, the optional Claude Haiku and its price as the doc states it); how to run it locally; the test results (counts from `sh scripts/test_all.sh`); the evaluation against what carriers did (from `eval/report.md`); the limits and open risks (design doc D14); the team and who built what. No credits or lines naming AI tools.

**U12. Demo (about 4 h with rehearsals)**

Script, 3 to 5 minutes: the problem; the event as the agent saw it on 1 March, graded, with the alert rule; the card and its pick; change fuel on board and watch the options update; approvals, the two-key rule and a refused role; release to the outbox; the JWLA-033 switch issuing a fresh card; the score against carriers; close. Rehearse twice with Dr Bright and justkiki playing approvers. Record it only if the hackathon asks for a video. Final check: the live link in a private window, CI green, and `sh scripts/check_attribution.sh` passes.

## Sunday 20 Dec

Final deploy and submit by 18:00 WAT (move this if you learn the exact deadline). Nothing new goes in on Sunday.

## Your cut order if you fall behind

U7 noon report parser, then U6 as a separate process (the page already supersedes cards on input change), then U4's SQLite service (keep the in-browser log and say so in the README). Never cut U1, U2, U3, U5's approval gate, U11 or U12.
