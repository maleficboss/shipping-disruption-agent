# Shipping disruption agent: Hormuz decision card

When a security event hits a container ship's route, this agent builds a decision card for the shipping line's operations centre and the ship's master. The card sets five options side by side (continue, hold, divert, reroute or turn back), checks each one's fuel against a safety reserve, costs it for ship and cargo together, rates its risk, recommends one plan and drafts the messages that plan needs. A named person must approve every message, and nothing is ever sent: fully approved messages are written to an outbox folder.

It is built for the people who make that call under time pressure: the duty operations manager, the company security officer (CSO) and the master, who keeps the final say under SOLAS V/34-1. The test case is a replay of the Strait of Hormuz closure as it stood at 23:59 UTC on 1 March 2026, using only what was public by then.

**Live demo: https://maleficboss.github.io/shipping-disruption-agent/**

The public page opens on the worked example. On load it checks that its copy of `card_model.js` matches the hash in the design doc and that it reproduces the golden file exactly, and it shows both results as green chips at the top. You can change any input and watch the options update. On the public page approvals are kept in your browser only and there is no outbox; run it locally (below) to use the approval service.

## The answer for the worked example

The ship is MV Scenario Express (fictional, 6,500 TEU, Liberia flag) at P2 in the Arabian Sea, 20.00N 62.00E, at 14 knots with 600 t of fuel on board and 3,240 boxes bound for Jebel Ali, including 200 reefers and 40 boxes of dangerous goods.

The card recommends a two-step plan: **hold at P2 for up to 48 hours while Salalah confirms berth, reefer plugs and cargo acceptance, then divert to Salalah**. The plan costs **USD 7,116,807** across ship and cargo (USD 302,876 for the hold and USD 6,813,931 for the diversion), against USD 9.47 million for holding until the strait reopens on the assumed 60-day closure. Diverting only beats holding if the closure lasts more than 45 days, and the hold step keeps the cheaper choices open in case a port confirms or the strait reopens first. Every cheaper option is blocked, either because it enters waters listed by the Joint War Committee (the listing in force on 1 March) without CSO sign-off, or because a port has not confirmed plugs for 200 reefers.

## How it works

The research data lives in `data/context/` and is never edited. The pipeline (`pipeline/`) grades every source, keeps only what was public at the decision time, applies the alert rule, and writes three files to `data/out/`: `events.json`, `ports.json` and `sources.json`. The card page imports the one formula module, `model/card_model.js`, reads those files, and draws the card. The approval service (`service/`) runs the same model and the same approval rules on the server side, keeps a hash-chained log, and writes only fully approved messages to the outbox.

The replay rules are strict, and the counts prove the filter is working. The decision time is 23:59 UTC on 1 March 2026. Only rows whose `first_public` date is on or before that day and whose `replay_use` is `input` are used, which keeps **16 of 65** timeline rows, **13 of 25** port status rows and **15 of 43** cost rows. Only a grade A source can raise an alert, and only once a second, independent source from a different publisher confirms it. Here the alert is raised by JMIC Update 001 (grade A, 1 March) and confirmed by MSC's order to send ships to shelter and Maersk's suspension of Hormuz crossings (both grade B, 1 March). Anything published later is labelled look-ahead wherever it appears. Every number on the card carries a source and a date, or the label "assumed".

Design doc D1 lists eleven components. The MVP builds ten of them; the live source watcher is the one the team plan cuts first, so the replay reads the research files instead.

| # | Component | Job | In the MVP |
|---|---|---|---|
| 1 | Source watcher | Polls UKMTO, JMIC, JWC, carrier and P&I pages; stores each file with its hash | Not built (step B6, cut). The replay reads `data/context/` |
| 2 | Source registry and grader | Maps each publisher to grade A, B, C or U; only A can raise an alert | Built: `pipeline/registry.json`, `grader.py`, `export_sources.py` (47 publishers) |
| 3 | Event extractor | Pulls threat type and area from the text | Built with keyword rules: `pipeline/extractor.py`, used by `replay_filter.py` |
| 4 | Fleet state | Position, speed, fuel on board, cargo | Built: `service/noon_report.py` reads a noon report into `data/out/fleet_state.json` and flags anything missing |
| 5 | Port registry | Specs and dated status for each candidate port | Built: `pipeline/build_ports.py` writes `ports.json` with stale flags; a port agent's reply is recorded in `service/overrides.json` |
| 6 | Card model | Options, port checks, fuel, cost, gates, two-step plan, break-even, sensitivity, replay score | Built: `model/card_model.js` 1.0.1, frozen, with its SHA-256 in `model/MODEL_SHA256.txt`; `card_guard.js` escalates a ship outside the route table |
| 7 | Card page | Shows the card, the inputs and the drafts; works offline; prints | Built: `web/index.html`, deployed to GitHub Pages, with an A4 print view |
| 8 | Drafting | Fills message templates with the card's numbers | Built: `web/drafts.js`, six messages plus an Inmarsat-C short form of the voyage instruction |
| 9 | Approval service and log | Approve, edit or reject each draft; append-only log chained by hashes | Built: `service/server.py` and `approval_log.py` (SQLite) |
| 10 | Outbound gateway | Sends only approved messages | Built as an outbox only: `service/outbox.py` writes files and sends nothing |
| 11 | Monitor | Re-runs the card when an input changes and supersedes the old card | Built: `service/monitor.py`; a new card version lapses every earlier approval |

The approval rules come from design doc D6. The voyage instruction needs the duty operations manager and the CSO, who must be two different people, and the head of network operations can stand in for the duty manager only after two hours. A role that cannot approve a message is refused with the reason, and so is an approval after the decision deadline. Once the instruction is released to the outbox, only the master can accept or override it, and an override needs a reason for the log.

## Tool choices and cost

The budget is free tiers only, with no API keys and no language model in the running system.

| What | Choice | Why | Cost |
|---|---|---|---|
| Card page hosting | GitHub Pages | One static page with no build step and no server to keep running | Free for public repositories |
| Tests and deploy | GitHub Actions | Runs every test suite, the model hash check and the commit attribution check on each push, then deploys the page from `main` | Free for public repositories |
| Card model | One plain ES module, run unchanged by Node and the browser | The page, the service and the tests share one set of formulas, so their numbers cannot drift apart | Free, with no npm packages |
| Pipeline and service | Python 3 standard library (`csv`, `json`, `http.server`, `sqlite3`, `hashlib`) | Nothing to install or pay for, and it runs on a laptop | Free |
| Approval log | SQLite, each row storing the previous row's SHA-256 | Append-only, and a changed or removed row breaks the chain, which the page shows | Free, ships with Python |
| Extraction and drafting | Keyword rules and message templates | Predictable, and a person can check exactly why each row was read the way it was | Free |
| Optional extraction model | Claude Haiku 5.5, off by default and not used in the MVP | Only if keyword rules prove too weak on live advisories | USD 0.10 per million input tokens and USD 0.50 per million output tokens as priced in design doc D1, with no free tier; the free fallback is the keyword rules the MVP already uses |
| Watcher packages | `httpx` and `pypdf` (`pipeline/requirements.txt`) | For fetching and reading UKMTO and JMIC PDFs once the watcher is built; the replay does not use them | Free, open source |
| Ship position and fuel | The ship's own noon reports | The carrier already receives them, so no paid tracking is needed | Free |
| AIS | aisstream.io, not used | It would only support the noon reports, as a grade C source | Free, but new sign-ups were disabled when checked in December 2026 |
| Ship-tracking analysis | Kpler, not used as a data feed | Kpler replied by email on 14 December 2026 that its data is available only on paid plans, with no free or academic access, and that a trial's AIS history covers only the last 30 days, so it cannot reach February or March 2026. The design therefore uses no Kpler feed. Kpler's public analysis page of 4 March is grade C and supports only answer-key rows AK13, AK14, AK17 and AK18, which are used for scoring and never as inputs | Paid plans only |
| Fuel price | In the replay, OPIS Fujairah VLSFO of 27 February from `cost_sheet.csv`; in live use, the carrier's own bunker desk quote | A carrier already has its own quotes | OPIS is a paid subscription with no published price; the agent does not need it (design doc D2) |
| Font | Overpass from Google Fonts | Legible tables and numbers | Free; the page falls back to system fonts offline |

## Run it locally

You need Node 18 or later and Python 3.10 or later. On Windows, run the `sh` commands in Git Bash. On macOS and Linux, type `python3` where it says `python`.

```sh
sh scripts/setup.sh          # once after cloning: turns on the git hooks and runs the golden test
sh scripts/test_all.sh       # every test suite
python pipeline/run_all.py   # rebuilds events.json, ports.json and sources.json in data/out/
python service/server.py     # the card page and the approval service
```

Then open http://localhost:8000/web/. To have the card reissued when a fact changes, run `python service/monitor.py` in a second terminal and put the fact in `service/overrides.json`, for example `{"port_confirmed": true}`. The monitor issues a new card version within 10 seconds and the page shows it within another 15. To start again after a rehearsal, stop both programs, delete `service/approvals.sqlite` and `service/outbox/`, and run `git checkout -- data/out/card_latest.json data/out/fleet_state.json service/overrides.json`. More detail is in `service/README.md`.

## Test results

From `sh scripts/test_all.sh`, run on 19 December 2026 at commit `0c981d3`. Every suite passed.

| Suite | What it checks | Passed |
|---|---|---|
| `model/test_card_model.mjs` | The golden file, and safety properties such as a Critical option never being recommended | 7 |
| `pipeline/tests` | Registry and grades, the replay filter counts, the alert rule, the extractor, ports and sources, and that the committed `data/out/` files match what the code builds | 60 |
| `service/tests` | Approvals, the hash chain, the outbox gate, the monitor, deadlines and noon reports | 42 |
| `web/data.test.mjs` | The page's loader refuses files that break the replay or alert rules | 12 |
| `web/drafts.test.mjs` | Drafted messages, roles and refusals | 15 |
| `eval/answer_key.test.mjs` | The model's built-in answer key against `answer_key.csv` | 4 |
| `eval/edge_cases.test.mjs` | Every edge case in design doc D10 | 18 |
| `eval/parity.test.mjs` | The design doc, the model and `ports.json` all agree, including which ports are listed | 12 |
| **Total** | | **170** |

CI also checks the model file against its hash and checks that no commit names an AI tool as author or co-author.

## Evaluation against what carriers did

The card is scored against the eight rows of `data/context/answer_key.csv` marked "scoring only". These became public from 2 to 4 March 2026, after the decision time, so the card never sees them. A step matches a row when both have the same card option.

| Option | Scored rows | Rows |
|---|---|---|
| Continue | 0 | none |
| Hold | 3 | AK09 COSCO, AK13 16 ships holding (Kpler), AK18 Hapag-Lloyd LISBON EXPRESS (Kpler) |
| Divert | 4 | AK11 MSC End of Voyage, AK12 CMA CGM contingency ports, AK14 43 ships diverted (Kpler), AK17 MSC 15 of 18 Gulf ships (Kpler) |
| Reroute | 0 | none |
| Turn back | 1 | AK08 several carriers, at least 15 ships |

| Step | Card option | Matching rows | Share |
|---|---|---|---|
| 1 | Hold | AK09, AK13, AK18 | 3 of 8 |
| 2 | Divert | AK11, AK12, AK14, AK17 | 4 of 8 |

Both steps match actions carriers took, but this should be read with care. A two-step plan gets two chances to match, so each step is scored on its own: a plan that only held would score 3 of 8 and one that only diverted 4 of 8. No scored row names Salalah, so the rows show that carriers diverted, not that they chose this port. A match shows that other carriers made the same kind of choice, not that it was the best one, and the evidence is thin, because 6 of the 8 rows are grade C (four from Kpler and two from Lloyd's List). Under a strict reading of the "ships outside the strait" rule, AK09 (COSCO ships inside the Gulf) would not count, leaving hold 2, divert 4 and turn back 1, and both steps would still match. The full report is `eval/report.md`, rebuilt with `node eval/evaluate.mjs`.

## Limits and open risks

The three biggest open risks are the ones in design doc D14.

- **The cost ranking rests on assumed numbers.** Trucking rates and road circuity are assumed, and they are two of the three inputs that move cost most; closure length is the third. One real quote for trucking a box from Salalah to Jebel Ali would do more for the card's credibility than any other single fix.
- **Port facts are thin.** Reefer plugs, dangerous goods acceptance and yard space are unconfirmed for most candidates, and the pick depends on Salalah's plugs and on Oman to UAE roads and border posts clearing about 300 boxes a day (assumed). A standing list of alternate ports with confirmed specs, kept by the operations centre, would fix this.
- **Detection depends on PDFs.** UKMTO and JMIC publish PDFs without a feed, so a changed layout or a missed fetch means a missed alert. The watcher must raise its own alarm when a fetch fails, and the duty desk keeps reading the sites until the watcher has run clean for weeks.

The MVP has further limits that a user should know about.

- The live watcher is not built, so a new advisory has to be entered by a person. The brief asks for a card within 30 minutes of a grade A advisory; computing the card takes about 0.1 ms in Node 22 (measured on 19 December 2026), so the 30 minutes depend on how quickly the duty desk records the advisory.
- Approvers type their names rather than log in, so the log records who someone said they were. The approval service answers only on the computer it runs on.
- The model knows three positions (P1, P2 and the H1 holding area) and two speeds (14 and 18 knots). A ship outside the route table gets an escalation card with no options, costs or messages.
- Port specs were read in December 2026 and are assumed unchanged since 1 March. Jeddah, used by the Red Sea reroute, is not in `ports.csv`, so the page shows no status for it.
- Where a CSV's grade disagrees with the brief's grade rules, the registry follows the rules: Kuehne+Nagel (a forwarder) and the Financial Times are graded U, so six rows (T08, T19, T28, T30, T31 and C24) are reported as grade mismatches. None of them is a replay input.
- A security review of a local copy (text injection through advisories and port replies, bypassing the two-person approval, tampering with the log, path traversal in the outbox and file server, and a secrets scan) was planned but has not been done.

## Who built what

| Person | GitHub | Built |
|---|---|---|
| Usman (lead) | `maleficboss` | The card model, the card page, drafting, the approval service and log, the outbox, the monitor, the noon report parser, integration and deployment; and the data lane (`pipeline/`) after it was handed over |
| Dr Bright | `abdulsamad001` | Owned the data lane. When Dr Bright lost power, the lane was handed over to Usman, who built it |
| justkiki | `justkiki1` | The evaluation lane (`eval/`): edge-case tests for every case in design doc D10, the answer-key check, the evaluation against carriers, and the doc and model parity checks |

## Layout

| Folder | What | Owner |
|---|---|---|
| `model/` | `card_model.js`, the one formula module, its golden file and tests | Usman |
| `web/` | The decision card page | Usman |
| `service/` | Approvals, hash-chained log, outbox, monitor, noon reports | Usman |
| `pipeline/` | Source grading, replay filter, event extraction, ports, sources | Dr Bright's lane, built by Usman |
| `eval/` | Edge cases, answer-key evaluation, parity checks | justkiki |
| `data/context/` | The research data (read only) | |
| `data/out/` | Generated JSON the page reads | |
| `docs/` | Design doc, brief, team plan, interfaces, change requests, demo script | Usman |

The full design, with every formula and source, is `docs/design_doc.md`; the brief is `docs/capstone_prompt.md`; the rules for working in this repo are in `AGENTS.md`.
