"""build_ports.py: the nine candidate ports, their fixed facts, and each one's status as known at the decision time.

Run from the repo root:  python pipeline/build_ports.py      (writes data/out/ports.json, docs/INTERFACES.md section 2)

- facts: the ports.csv columns as strings, empty ones left out. The `note` column is left out too, because two notes
  describe what happened after the decision time (Salalah's liquid terminals on 3 Mar, Fujairah's force majeure on 4 to
  5 Mar), which would be look-ahead in a replay file. Raised in docs/CHANGE_REQUESTS.md.
- status: the latest port_status_by_date.csv row for that port that passes the replay filter (replay_filter.passes), or
  null. Rows for a whole region ("all Gulf and Gulf of Oman ports") are not any one port's status.
- listed_on_decision_date: from the latest JWC listing row for the port that passes the filter, which is JWLA-032 (in
  force on 1 Mar): "listed" is true, "not listed" is false. JWLA-033 (3 Mar, adds Oman) is look-ahead and never used.
  It must agree with `listed` in model/card_model.js; eval/parity.test.mjs checks it.
- status_age_hours: hours from the start of the status date (00:00 UTC) to the decision time. Rows give a day, not a
  time, so the start of the day is the cautious reading.
- stale: the status is more than 24 hours old at the decision time (assumed limit, INTERFACES section 2), or there is none.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

from common import DECISION_TIME, OUT, read_rows, shown, utc_now, write_json
from grader import explain
from replay_filter import passes

STALE_AFTER_HOURS = 24
NO_STATUS = "no status found by the decision time"
TOO_OLD = f"status older than {STALE_AFTER_HOURS} h at the decision time: treat as unconfirmed"
LEFT_OUT_OF_FACTS = ("port", "country", "note")


def _utc(day: str) -> datetime:
    return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc)


def age_hours(day: str) -> float:
    decision = datetime.strptime(DECISION_TIME, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return round((decision - _utc(day)).total_seconds() / 3600, 2)


def latest(rows: list[dict]) -> dict | None:
    return max(rows, key=lambda r: (r["date"], r["first_public"], r["_n"])) if rows else None


def build(ports: list[dict] | None = None, statuses: list[dict] | None = None, generated_at: str | None = None) -> dict:
    ports = read_rows("ports") if ports is None else ports
    statuses = read_rows("port_status") if statuses is None else statuses
    kept = [dict(r, _n=n) for n, r in enumerate(statuses, 1) if passes(r, "port_status")]
    out = []
    for p in ports:
        name = p["port"]
        mine = [r for r in kept if r["port"] == name]
        listing = latest([r for r in mine if r["status_type"] == "jwc_listed"])
        s = latest(mine)
        flags = []
        status = None
        age = None
        if listing is None:
            listed = None
            flags.append("no war-risk listing found by the decision time")
        else:
            listed = listing["status"].strip().lower().startswith("listed")
        if s is None:
            flags.append(NO_STATUS)
        else:
            e = explain(s["source"], s["source_url"])
            status = {"text": s["status"], "date": s["date"], "first_public": s["first_public"], "type": s["status_type"],
                      "source": s["source"], "grade": e["grade"], "url": s["source_url"]}
            age = age_hours(s["date"])
            if age > STALE_AFTER_HOURS:
                flags.append(TOO_OLD)
            if s["status_type"] == "jwc_listed":
                flags.append(f"the latest status is the war-risk listing ({s['source']}), not a report on port operations")
            if e["grade"] == "U":
                flags.append(f"status rests on {e['publisher']} (grade U): a lead only; check it at the source")
            if s.get("source_grade") and s["source_grade"] != e["grade"]:
                flags.append(f"grade-mismatch: the registry grades {e['publisher']} {e['grade']}, the CSV says {s['source_grade']}")
        out.append({
            "name": name,
            "country": p["country"],
            "listed_on_decision_date": listed,
            "facts": {k: v for k, v in p.items() if k not in LEFT_OUT_OF_FACTS and not k.startswith("_") and v.strip()},
            "status": status,
            "status_age_hours": age,
            "stale": status is None or age > STALE_AFTER_HOURS,
            "flags": flags,
        })
    return {
        "schema": "ports/1",
        "generated_at": generated_at or utc_now(),
        "decision_time": DECISION_TIME,
        "stale_after_hours": STALE_AFTER_HOURS,
        "ports": out,
    }


def main(out: Path = OUT) -> int:
    data = build()
    path = out / "ports.json"
    write_json(path, data)
    print(f"Wrote {shown(path)}: {len(data['ports'])} ports, "
          f"{sum(p['stale'] for p in data['ports'])} stale.")
    for p in data["ports"]:
        s = p["status"]
        print(f"  {p['name']:<12} listed {str(p['listed_on_decision_date']).lower():<5}  "
              f"{(s['text'] + ', ' + s['date']) if s else 'no status'}{'  (stale)' if p['stale'] else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
