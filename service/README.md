# service/ (owner: Usman)

The parts that need a process: approvals, the outbox, the monitor and the noon report parser. Python standard library only (http.server, sqlite3, hashlib).

| File | Job |
|---|---|
| `server.py` | Serves the repo folder and the approval API on http://localhost:8000 |
| `approval_log.py` | Append-only SQLite log; each row stores the previous row's hash (hash chain); `verify()` checks the chain |
| `outbox.py` | Writes approved messages to `service/outbox/`; refuses anything not fully approved. Sends nothing |
| `monitor.py` | Re-computes the card when an input file changes and issues a new card version; earlier approvals lapse |
| `card_cli.mjs` | Runs `model/card_model.js` from the command line for the monitor |
| `noon_report.py` | Parses a ship's noon report into `data/out/fleet_state.json` |
