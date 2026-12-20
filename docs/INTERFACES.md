# Interfaces between lanes

These are the files and calls that pass between Usman's, Dr Bright's and justkiki's work. Build to these shapes exactly. If a shape has to change, add a row to `docs/CHANGE_REQUESTS.md` first and tell the other owner; never change it silently.

All JSON files: UTF-8, 2-space indent, keys in the order shown, times in UTC as ISO 8601 (`2026-03-01T23:59:00Z`). Every generated file starts with a `schema` and a `generated_at` field. Generated files in `data/out/` are committed so the live page can read them.

Who writes what:

| File or call | Written by | Read by |
|---|---|---|
| `data/out/events.json` | Dr Bright (`pipeline/replay_filter.py`) | Usman (card page "What happened"), justkiki (parity) |
| `data/out/ports.json` | Dr Bright (`pipeline/build_ports.py`) | Usman (card page "Ports"), justkiki (parity) |
| `data/out/sources.json` | Dr Bright (`pipeline/grader.py` or `export_sources.py`) | Usman (card page "Sources and model") |
| `data/out/fleet_state.json` | Usman (`service/noon_report.py`) | Usman (page inputs, monitor) |
| `data/out/card_latest.json` | Usman (`service/monitor.py`) | Usman (page), justkiki (evaluate) |
| `eval/report.json`, `eval/report.md` | justkiki (`eval/evaluate.mjs`) | Usman (README, page "Replay score") |
| Approval API and SQLite log | Usman (`service/`) | Usman (page) |

## 1. `data/out/events.json` (Dr Bright)

Everything the agent could see about the event at the decision time, graded, with the alert decision.

```json
{
  "schema": "events/1",
  "generated_at": "2026-12-16T10:00:00Z",
  "decision_time": "2026-03-01T23:59:00Z",
  "filter": "first_public <= 2026-03-01 and replay_use = input",
  "counts": { "timeline_rows": 65, "timeline_kept": 16, "port_status_rows": 25, "port_status_kept": 13, "cost_rows": 43, "cost_kept": 15 },
  "events": [
    {
      "id": "T10",
      "date": "2026-03-01",
      "date_precision": "day",
      "first_public": "2026-03-01",
      "event": "JMIC Update 001: threat raised to CRITICAL ...",
      "threat_type": "strike",
      "area": "Gulf of Oman",
      "source": "JMIC Update 001",
      "publisher": "JMIC",
      "grade": "A",
      "url": "https://www.ukmto.org/...",
      "label": "sourced",
      "role": "alert"
    }
  ],
  "alert": {
    "raised": true,
    "trigger": "T10",
    "confirmed_by": ["T12", "T14"],
    "text": "Alert raised by JMIC Update 001 (grade A) and confirmed by a second, independent source: ..."
  },
  "watch_items": [ { "id": "T06", "reason": "grade B only, no grade A trigger" } ],
  "flags": [ { "type": "date-conflict", "id": "T17", "text": "Hapag-Lloyd suspension: notice undated; date rests on a grade U report" } ]
}
```

Field rules:
- `id`: `T` plus the two-digit row number in `hormuz_event_timeline.csv` (first data row is `T01`). Port status rows use `PS01`... and cost rows `C01`... in the same way, if you list them.
- `events`: only timeline rows that pass the filter, oldest first.
- `threat_type`: one of `strike`, `closure`, `seizure`, `listing`, `sanctions`, `interference`, `other` (set by the extractor's keyword rules).
- `grade`: from `pipeline/registry.json` by publisher; it must match the CSV's `source_grade` or the row gets a `grade-mismatch` flag.
- `label`: `sourced` for grades A and B, `unconfirmed` for C, `lead` for U.
- `role`: `alert` (the grade A trigger), `confirmation` (the independent second source), `watch` (grade B with no A trigger) or `info`.
- `alert`: grade A plus a second source from a different publisher that is not quoting the first. `null` if no alert.
- `flags[].type`: `look-ahead`, `weak-source`, `grade-mismatch`, `date-conflict`, `stale`.
- The rows kept on 15 Dec 2026 were T01 to T07 and T10 to T18. The expected counts (16 of 65 timeline rows, 13 of 25 port status rows, 15 of 43 cost rows) were checked on 15 Dec 2026; a different count means the filter is wrong.

## 2. `data/out/ports.json` (Dr Bright)

```json
{
  "schema": "ports/1",
  "generated_at": "2026-12-16T10:00:00Z",
  "decision_time": "2026-03-01T23:59:00Z",
  "stale_after_hours": 24,
  "ports": [
    {
      "name": "Salalah",
      "country": "Oman",
      "listed_on_decision_date": false,
      "facts": { "max_draft_m": "16-18", "reefer_plugs": "...", "dg_acceptance": "...", "bunkering": "...", "source": "...", "source_grade": "B", "source_url": "..." },
      "status": { "text": "...", "date": "2026-02-28", "first_public": "2026-02-28", "type": "jwc_listed", "source": "...", "grade": "A", "url": "..." },
      "status_age_hours": 47.98,
      "stale": true,
      "flags": ["status older than 24 h at the decision time: treat as unconfirmed"]
    }
  ]
}
```

Field rules:
- `name`: exactly as in `ports.csv` (`Jebel Ali`, `Khor Fakkan`, `Fujairah`, `Sohar`, `Duqm`, `Salalah`, `Mundra`, `Nhava Sheva`, `Colombo`). These match the keys of `PORTS` in `model/card_model.js`. The model also has `Jeddah`, which is not in `ports.csv`; leave it out.
- `facts`: the `ports.csv` columns as they are (strings), empty columns left out. The `note` column is deliberately left out, because the Fujairah and Salalah notes describe events after the decision time (Fujairah's bunker suppliers declared force majeure on 4 to 5 Mar; Salalah's liquid terminals were suspended about 3 Mar, JMIC Update 003), which would be look-ahead in a replay file.
- `status`: the latest `port_status_by_date.csv` row for that port that passes the replay filter, or `null` (then add the flag "no status found by the decision time").
- `listed_on_decision_date`: from the JWC listing in force on 1 March (JWLA-032). Must agree with `listed` in the model's `PORTS`; justkiki's parity test checks it.
- `stale`: true when `status_age_hours` is more than `stale_after_hours`, or when `status` is `null`.

## 3. `data/out/sources.json` (Dr Bright)

```json
{
  "schema": "sources/1",
  "generated_at": "2026-12-16T10:00:00Z",
  "publishers": [
    { "publisher": "UKMTO", "grade": "A", "domains": ["ukmto.org"], "can_alert": true, "note": "" }
  ]
}
```

Only grade A has `can_alert: true`. `domains` is the allowlist the watcher fetches from (HTTPS only).

## 4. `data/out/fleet_state.json` (Usman)

```json
{
  "schema": "fleet/1",
  "generated_at": "2026-12-16T10:00:00Z",
  "ships": [
    {
      "ship": "MV Scenario Express",
      "report_type": "special position report",
      "report_time_utc": "2026-03-01T23:59:00Z",
      "lat": 20.0, "lon": 62.0,
      "position": "P2",
      "position_match_nm": 0.0,
      "speed_kn": 14,
      "rob_t": 600,
      "age_hours_at_decision": 0.0,
      "stale": false,
      "flags": [],
      "source_file": "service/tests/fixtures/noon_report_sample.txt"
    }
  ]
}
```

`position` is the nearest named position the model knows (`P1`, `P2`, `H1`); if the reported point is more than 30 nm from all of them (assumed limit), `position` is `null`, the card escalates, and the page says the ship is outside the route table. `position`, `speed_kn` and `rob_t` feed the model inputs of the same names. A report older than 24 hours at the decision time is `stale` and shown amber. `report_type` is `noon report` or `special position report`; the sample is a special one, because 23:59 UTC is 03:59 ship's time at P2. A line that is missing, unreadable or given twice leaves its value `null` and adds a text to `flags`; the page and the monitor don't use a report with flags.

## 5. `data/out/card_latest.json` (Usman)

```json
{
  "schema": "card/1",
  "generated_at": "2026-12-16T10:00:00Z",
  "card_id": "HMZ-FA7D2F0F",
  "version": 1,
  "supersedes": null,
  "reason": "first card",
  "model_version": "1.0.1 (12 Dec 2026)",
  "input_hash": "sha256 hex",
  "inputs": { "position": "P2", "speed_kn": 14, "rob_t": 600 },
  "pick": "Divert to Salalah",
  "pick_option": "divert",
  "steps": [ { "step": 1, "option": "hold", "text": "...", "cost_usd": 302876 }, { "step": 2, "option": "divert", "text": "...", "cost_usd": 6813931 } ],
  "plan_total_usd": 7116807,
  "timeline": { "card_issued": "...", "backup_approver_after": "...", "decision_deadline": "..." }
}
```

- `inputs`: only the inputs that differ from `DEFAULTS`.
- `card_id`: `HMZ-` plus the FNV-1a 32-bit hash (upper-case hex) of `JSON.stringify(p)`, where `p = { ...DEFAULTS, ...inputs }`. This is how `web/index.html` already builds it, so the page and the monitor agree.
- `input_hash`: SHA-256 hex of the same `JSON.stringify(p)` string.
- A new version is written whenever `input_hash` changes. `supersedes` holds the previous `card_id`, and `reason` names the input that changed and its file. Approvals never carry over to a new version, and a version number anyone has acted on is never reused.
- The inputs come from `fleet_state.json` (position, speed, fuel) and from `service/overrides.json`, where the ops desk records facts by hand. That file is one JSON object with any of `port_confirmed`, `salalah_full`, `reefer_confirmed_ports`, `bunker_unavailable_ports`, `fujairah_bunker_fm`, `cso_accepts_high_risk` and `extra_listed_ports`; `{}` means nothing recorded.
- `pick`, `pick_option` and `plan_total_usd` are `null` when no option passes the gates or the ship is outside the route table.

## 6. Approval API and log (Usman)

`python service/server.py` serves the repo folder and these calls on http://localhost:8000. The page uses them when `/api/health` answers; on GitHub Pages (no server) it falls back to its in-browser log and says so. A call that breaks a rule gets HTTP 409 and `{"refused": "the reason"}`, a malformed one gets 400 and `{"error": "..."}`, and neither stores anything.

| Call | Body or result |
|---|---|
| `GET /api/health` | `{"ok": true, "log_rows": 12}` |
| `GET /api/clock`, `POST /api/clock` | `{"replay_time": "2026-03-01T23:59:00Z"}`. The replay clock starts at the decision time and only moves forward; `POST` moves it. The 2-hour backup rule and the deadline are judged on this time, not on today's date. Passing the deadline logs the `missed_deadline` row |
| `POST /api/decision` | `{card_id, card_version, model_version, input_hash, inputs, message_id, draft_text, approver, role, decision, edit_text, channel, note}` returns the stored row. `inputs` is the same object as in section 5; the server recomputes the card from it and refuses if `card_id` or `input_hash` doesn't match. `draft_text` must be the current text, so nobody approves wording that has since changed. `approver` is the person's name and can't be empty. `note` is the master's reason: needed for `master_override`, optional for `master_accept` |
| `GET /api/log` | All rows, oldest first |
| `GET /api/log/verify` | `{"ok": true, "rows": 12}` or `{"ok": false, "broken_at": 7}` |
| `POST /api/send` | `{card_id, card_version, message_id}`: writes the approved message to `service/outbox/` if every required approval is in for that card version; otherwise refuses with the missing roles. Also refused: a rejected or already released message, a superseded card, the deadline passed, approvals of a different text, or a broken log chain. The version is needed because the same inputs always give the same `card_id` |
| `GET /api/card/latest` | `data/out/card_latest.json`, or the worked example as version 1 until the monitor has written that file. Only this card version can be approved; a what-if card made by changing inputs on the page can't |

SQLite table `approvals` (file `service/approvals.sqlite`, not committed):

| Column | Meaning |
|---|---|
| `seq` | Row number, never reused |
| `utc_time` | Server time of the action |
| `replay_time` | Replay clock at the action |
| `card_id`, `card_version`, `model_version`, `input_hash` | Which card the action applies to |
| `message_id` | `master`, `port`, `ja`, `cargo`, `ins` or `ukmto` (the keys the page already uses) |
| `draft_hash` | SHA-256 of the draft text as approved |
| `approver`, `role` | Named person and role: `Duty ops manager`, `Head of network ops`, `CSO`, `Commercial or legal`, `Master` |
| `decision` | `approve`, `edit`, `reject`, `master_accept`, `master_override`, `missed_deadline`, `superseded`, `sent`. `sent` means written to the outbox: the MVP sends nothing |
| `edit_text` | The edited text, if any |
| `channel` | Email over VSAT, Inmarsat-C, DCSA Port Call, email, portal |
| `send_result`, `ack` | `send_result` is filled by the outbox. `ack` holds the master's note, if any, or on a `superseded` row the new card and the reason |
| `prev_hash`, `row_hash` | `row_hash` = SHA-256 of `prev_hash` plus the row's other fields as sorted-key JSON (UTF-8, `", "` and `": "` as separators). The first row's `prev_hash` is 64 zeros |

The outbox holds one folder per card version, `service/outbox/<card_id>_v<version>/`, not committed. Each release writes `<message_id>.txt` (the approved text; its SHA-256 is `draft_hash`) and `<message_id>.json` (who approved it and when). An unedited voyage instruction also gets `master_inmarsat_c.txt`, its short version.

Approval rules (design doc B7 and D6): the voyage instruction always needs two people, whatever the risk tier: the duty ops manager (or head of network ops after 2 hours) and the CSO, who co-signs the security content. Once it is released, the master accepts or overrides it (SOLAS V/34-1); an override needs a reason. The End of Voyage notice also needs commercial or legal. Insurer notices need the CSO (or the duty ops manager after 2 hours). Two approvals of one message must come from two different people. An edit resets that message's approvals. A new card version lapses every approval. If the voyage instruction isn't released by the deadline, nothing more can be approved or released, one `missed_deadline` row is logged for that card version, and the page shows the CSO alert (the MVP sends nothing). The model fixes the deadline at 05:59 UTC, so a new card version issued later is late from the start.

## 7. `eval/report.json` (justkiki)

```json
{
  "schema": "eval/1",
  "generated_at": "2026-12-16T10:00:00Z",
  "card_id": "HMZ-FA7D2F0F",
  "scored_rows": 8,
  "split": { "continue": 0, "hold": 3, "divert": 4, "reroute": 0, "turn_back": 1 },
  "per_step": [ { "step": 1, "option": "hold", "match": true, "matched_rows": ["AK09", "AK13", "AK18"], "share": "3 of 8" } ],
  "answer_key_matches_model": true,
  "cautions": ["A two-step plan gets two chances to match, so each step is scored on its own", "No scored row names Salalah"]
}
```
