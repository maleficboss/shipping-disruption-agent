# service/ (owner: Usman)

The parts that need a process: approvals, the outbox, the monitor and the noon report parser. Python standard library only (http.server, sqlite3, hashlib), plus Node 18 or later to run the card model.

Run it from the repo root, then open http://localhost:8000/web/

    python3 service/server.py

It answers only on this computer. Names are typed, not logged in, so the log shows who someone said they were. To start again with an empty log, stop the server and delete `service/approvals.sqlite`.

| File | Job |
|---|---|
| `server.py` | Serves the repo folder and the approval API on http://localhost:8000 |
| `approval_log.py` | Append-only SQLite log; each row stores the previous row's hash (hash chain); `verify()` checks the chain |
| `outbox.py` | Writes approved messages to `service/outbox/<card_id>_v<version>/`; refuses anything not fully approved. Sends nothing |
| `monitor.py` | Re-computes the card when an input file changes and issues a new card version; earlier approvals lapse |
| `card_cli.mjs` | Runs the card model, the drafts and the approval rules for the Python code, so each is written once |
| `noon_report.py` | Parses a ship's noon report into `data/out/fleet_state.json` |
