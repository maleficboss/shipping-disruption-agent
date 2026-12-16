# service/ (owner: Usman)

The parts that need a process: approvals, the outbox, the monitor and the noon report parser. Python standard library only (http.server, sqlite3, hashlib), plus Node 18 or later to run the card model.

Run these from the repo root, each in its own terminal, then open http://localhost:8000/web/

    python3 service/server.py
    python3 service/monitor.py

To record a fact, such as Salalah confirming, put it in `service/overrides.json` (for example `{"port_confirmed": true}`). The monitor issues a new card version within 10 seconds and the page shows it within another 15.

To load a ship's report, run `python3 service/noon_report.py report.txt` (without a file name it reads the sample).

To keep a paper copy of the card, its messages and the log, print the page (Ctrl+P).

The server answers only on this computer. Names are typed, not logged in, so the log shows who someone said they were.

To start again after a rehearsal, stop both programs and run:

    rm -rf service/approvals.sqlite service/outbox
    git checkout -- data/out/card_latest.json data/out/fleet_state.json service/overrides.json

| File | Job |
|---|---|
| `server.py` | Serves the repo folder and the approval API on http://localhost:8000 |
| `approval_log.py` | Append-only SQLite log; each row stores the previous row's hash (hash chain); `verify()` checks the chain |
| `outbox.py` | Writes approved messages to `service/outbox/<card_id>_v<version>/`; refuses anything not fully approved. Sends nothing |
| `monitor.py` | Re-computes the card when an input file changes and issues a new card version; earlier approvals lapse |
| `overrides.json` | Facts the ops desk records by hand, read by the monitor |
| `card_cli.mjs` | Runs the card model, the drafts and the approval rules for the Python code, so each is written once |
| `noon_report.py` | Reads a ship's noon or special position report into `data/out/fleet_state.json`; flags anything missing |
