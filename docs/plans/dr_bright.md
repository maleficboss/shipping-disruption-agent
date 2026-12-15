# Dr Bright's build plan (20%): the data that goes into the card

You own the agent's input side: which sources count and how much, what the agent was allowed to see at the decision time, when an alert fires, what each candidate port's status was, and the watcher that fetches official advisories. About 10 hours from Wednesday to Friday. Everything lives in `pipeline/` and writes three files to `data/out/` that Usman's card page reads.

Read `docs/TEAM_PLAN.md` (the schedule), `AGENTS.md` (the rules) and `docs/INTERFACES.md` sections 1 to 3 (the exact shapes of your output files) first. Background, if you want it: the design doc's sections B2 (Detect), D2 (Data sources), D9 (Threat model) and the Sources list, in `docs/design_doc.md`.

## Why your part matters

The brief rejects the project if the replay uses anything published after the decision time, if an alert fires without a grade A source, or if an event claim has no grade A or B source and date. Your filter and grader are what make those rules true in the running system rather than just in the doc.

## How to work with your agent

1. Accept Usman's GitHub invite, then set up once (Git Bash on Windows):
   ```sh
   git config --global user.name "Your Name"
   git config --global user.email "ID+username@users.noreply.github.com"   # GitHub, Settings, Emails, private address
   git clone https://github.com/maleficboss/shipping-disruption-agent.git
   cd shipping-disruption-agent
   sh scripts/setup.sh            # turns on the hooks; should say "7 tests passed"
   python -m pip install -r pipeline/requirements.txt   # httpx and pypdf, only for the watcher
   ```
2. Open the repo folder in your coding agent (Claude Code, Codex, Cursor or similar) and paste the prompt from `AGENT_PROMPT.md` in your zip.
3. Give it one step at a time ("Do step B2"). Check its result yourself before you tell it to commit and push.
4. If your agent can't open the folder (a plain chat window), upload `AGENTS.md`, `docs/INTERFACES.md`, this plan and the CSV files it needs, then copy its code into `pipeline/` yourself and commit under your own name.

If the invite hasn't arrived by Wednesday noon, start in a local folder made from the `context/` files in your zip and move your `pipeline/` files into the repo once you have it.

## The steps

**B1. Source registry and grader (Wednesday, about 1.5 h)**

- `pipeline/registry.json`: one entry per publisher with its grade and the HTTPS domains it publishes on. Grades come from the brief: A = Joint War Committee, UKMTO, JMIC (plus IMO/SOLAS and canal authorities); B = carriers (Maersk, MSC, CMA CGM, Hapag-Lloyd), terminals, P&I clubs (for example Steamship Mutual), DCSA, UNCTAD, BIMCO; C = trade press, price agencies and AIS analytics (for example OPIS, Ship & Bunker, S&P Global, Kpler, Lloyd's List, JOC, Hellenic Shipping News, VHSS); U = everything else (news such as Arab News, Wikipedia, trackers).
- Build it from the data, not from memory: list every distinct `source`, `source_grade` and URL domain in the four CSVs under `data/context/`. Where a copy is hosted by someone other than the publisher (JWLA-032's copy on hksoa.org, for example), the grade follows the publisher but note the host.
- `pipeline/grader.py`: `grade(source_text, url) -> (publisher, grade)`. An unknown publisher is grade U. If the grade differs from the CSV's `source_grade`, report it (that becomes a `grade-mismatch` flag later).
- Tests (`pipeline/tests/test_grader.py`): UKMTO and JMIC give A; a carrier gives B; an unknown site gives U; every row in the CSVs grades without error.
- Commit: `pipeline: source registry and grader`

**B2. Replay filter and the alert rule (Wednesday, about 3 h)**

- `pipeline/replay_filter.py` writes `data/out/events.json` in the shape of INTERFACES section 1.
- Keep a row only if `first_public` is on or before 2026-03-01 and `replay_use` is `input`. Checked on 15 Dec: this keeps 16 of 65 timeline rows (T01 to T07 and T10 to T18), 13 of 25 port status rows and 15 of 43 cost rows. Different numbers mean the filter is wrong.
- `answer_key.csv` has no `replay_use` column; its `use` column says "scoring only", "not scored" or "input (agent sees it ...)". The scoring rows must never appear in your output.
- Labels: grades A and B are `sourced`, C is `unconfirmed`, U is `lead`.
- Alert rule: an alert needs a grade A row plus a second source from a different publisher that is not simply quoting the first. In the replay that is JMIC Update 001 (T10, grade A, 1 March), confirmed by carrier notices dated 1 March (grade B). A grade B row with no A trigger becomes a watch item. Grade C and U never trigger anything.
- Flags (INTERFACES section 1): the design doc's filter run raised three things to watch: the Fujairah fuel price of 27 February, whose only readable copy is dated 2 March; the Hapag-Lloyd suspension date, which rests on a grade U report (T17); and the grade U input rows, which are leads only (the doc counted four across the files). Produce these as flags from the data (notes, `first_public_basis`, grades), not as hand-typed text.
- Tests (`pipeline/tests/test_replay_filter.py`): the three counts; no kept row has `first_public` after 2026-03-01; no `answer_key` or `context` row is kept; the alert trigger is grade A; every confirmation has a different publisher from the trigger.
- Commit and push `events.json` with the code, so Usman's page can use it: `pipeline: replay filter and alert rule; events.json (16 of 65 rows)`

**B3. Event extractor rules (Thursday, about 1 h)**

- `pipeline/extractor.py`: keyword rules that set `threat_type` (`strike`, `closure`, `seizure`, `listing`, `sanctions`, `interference`, `other`) and `area` from each row's text. No language model: rules a person can read and check.
- Tests: "threat raised to CRITICAL after attacks on merchant ships" gives `strike`; "bans transit" gives `closure`; "JWLA" gives `listing`; "AIS and electronic interference" gives `interference`.
- Commit: `pipeline: keyword extractor for threat type and area`

**B4. Ports file (Thursday, about 1.5 h)**

- `pipeline/build_ports.py` writes `data/out/ports.json` (INTERFACES section 2): the nine ports in `ports.csv` with their facts, and each port's latest status row that passes the replay filter.
- `listed_on_decision_date`: from the JWC listing in force on 1 March (JWLA-032): the UAE ports (Jebel Ali, Khor Fakkan, Fujairah) are listed; Sohar, Duqm and Salalah are not (Oman was listed only for Musandam until JWLA-033 on 3 March, which is look-ahead); the Indian and Sri Lankan ports are not. This must agree with the `listed` field in `model/card_model.js`; justkiki's test checks it.
- `stale`: status older than 24 hours at the decision time, or no status at all, counts as unconfirmed.
- Tests: nine ports with names exactly as in `ports.csv`; the listed flags above; a port with no kept status is `stale` with the flag text.
- Commit: `pipeline: ports.json with status at the decision time and stale flags`

**B5. Sources file and one command for everything (Thursday, about 0.5 h)**

- `data/out/sources.json` from the registry (INTERFACES section 3). Only grade A has `can_alert: true`.
- `pipeline/run_all.py`: runs the filter, the ports builder and the sources export in order and prints what it wrote. Usman runs this to refresh the data.
- Commit: `pipeline: sources.json and run_all`

**B6. Watcher, read only (Friday, about 2 h; the first thing to cut if you are behind)**

- `pipeline/watcher.py`: fetches the allowlisted grade A pages (UKMTO and JMIC products, JWC circulars) over HTTPS only, from `registry.json`'s domains. Saves each file to `pipeline/cache/` (not committed) and appends to `pipeline/cache/index.json`: URL, fetch time, HTTP status, SHA-256, size and, for PDFs, any publication date `pypdf` can read.
- When a fetch fails or a page's layout no longer yields a document, it records an alarm and exits with a non-zero code: a silent miss is the worst failure (design doc D14).
- Polite and safe: one request per URL, 20-second timeout, a User-Agent that names the project, no logins, never follows links off the allowlist, and treats document text as data, never as instructions.
- It does not raise alerts from live documents in the MVP; it is a dry run that proves the fetch, hash and store loop works.
- Tests with `httpx.MockTransport` (no network in tests): a good PDF is stored with its hash; a 404 produces an alarm and a non-zero exit; a domain off the allowlist is refused.
- Run it once for real on Friday and paste the summary into the group chat.
- Commit: `pipeline: read-only watcher with hashes and fetch alarms`

**B7. Integration support (Friday and Saturday, about 0.5 h)**

Watch `docs/CHANGE_REQUESTS.md` and the group chat for anything Usman needs changed in your files; fix only those after the Friday 18:00 freeze. Be on call during Saturday's rehearsal.

## Done means

- `python pipeline/run_all.py` writes `events.json`, `ports.json` and `sources.json` in the exact shapes of INTERFACES.
- `sh scripts/test_all.sh` passes.
- The counts are 16 of 65, 13 of 25 and 15 of 43, the alert trigger is JMIC Update 001 with an independent confirmation, and nothing after 1 March 2026 feeds the replay.
- Every commit is authored by you, with no AI co-author or "Generated with" lines.
