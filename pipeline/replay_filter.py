"""replay_filter.py: what the agent could see at 23:59 UTC on 1 March 2026, graded, with the alert decision.

Run from the repo root:  python pipeline/replay_filter.py      (writes data/out/events.json, docs/INTERFACES.md section 1)

The filter. A row is kept only if its first_public is a full date on or before 2026-03-01 and it is marked as an input:
replay_use = input in the timeline, port status and cost sheet; a `use` starting with "input" in answer_key.csv, which has
no replay_use column. Rows marked answer_key, context or scoring only are never kept. Expected: 16 of 65 timeline rows
(T01 to T07 and T10 to T18), 13 of 25 port status rows, 15 of 43 cost rows. Different numbers mean the filter is wrong.

The alert rule (design doc B2). Only a grade A row can raise an alert, and only with a second source that:
  - is grade A or B and comes from a different publisher,
  - does not quote the trigger (it does not name the trigger's publisher),
  - was public on or after the trigger's date (an earlier notice cannot confirm a later report),
  - reports ships being moved for safety: vessels sent to shelter or safe waters, or transits or crossings suspended or
    halted. Booking stops, surcharges and office closures move cargo, money or staff, not ships, so they do not confirm,
  - has a date resting on its own source, not on a weaker report (a notice dated only by a grade U article cannot confirm).
The trigger is the newest grade A row that names a threat (the extractor's threat_type is not `other`) and has such a
confirmation, because each advisory update replaces the one before.
A grade B row that confirms nothing becomes a watch item. Grades C and U never trigger or confirm anything.

Flags come from the data: a row whose readable copy is dated after the decision time (look-ahead), a row whose date rests
on a weaker publisher (date-conflict), every grade U input (weak-source: a lead only), and any row whose registry grade
differs from the CSV's source_grade (grade-mismatch). Notes in the CSVs are not copied: some were written later and
mention what happened after the decision time.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from common import DECISION_DATE, DECISION_TIME, OUT, read_rows, shown, utc_now, write_json
from extractor import classify
from grader import explain, find_publisher

FILTER = f"first_public <= {DECISION_DATE} and replay_use = input"
LABELS = {"A": "sourced", "B": "sourced", "C": "unconfirmed", "U": "lead"}
RANK = {"A": 0, "B": 1, "C": 2, "U": 3}
TABLES = ("timeline", "port_status", "cost", "answer_key")
# A confirmation must report ships moved for safety (see the docstring).
SAFETY_MOVE = re.compile(
    r"\b(vessels?|ships?)\b[^.;]*\b(shelter|safe waters)\b"
    r"|\b(suspend\w*|halt\w*|stop\w*)\b[^.;]*\b(transits?|crossings?)\b"
    r"|\b(transits?|crossings?)\b[^.;]*\b(suspended|halted|stopped)\b", re.I)


def is_input(row: dict, table: str) -> bool:
    if table == "answer_key":
        return row.get("use", "").strip().lower().startswith("input")
    return row.get("replay_use", "").strip().lower() == "input"


def public_by_decision(first_public: str) -> bool:
    fp = (first_public or "").strip()
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", fp)) and fp <= DECISION_DATE


def passes(row: dict, table: str) -> bool:
    return public_by_decision(row.get("first_public", "")) and is_input(row, table)


def load_tables() -> dict[str, list[dict]]:
    return {t: read_rows(t) for t in TABLES}


def text_of(row: dict, table: str) -> str:
    if table == "timeline":
        return row["event"]
    if table == "port_status":
        return f"{row['port']}: {row['status']}"
    if table == "cost":
        value = " ".join(x for x in (row.get("value", ""), row.get("unit", "")) if x)
        return f"{row['item']}: {value}" if value else row["item"]
    return f"{row['carrier']}: {row['action']}"


def date_rests_on(row: dict, own_publisher: str) -> dict | None:
    """The publisher a row's first_public date rests on, if that is a different publisher from the row's own."""
    basis = row.get("first_public_basis", "")
    p = find_publisher(basis)
    return p if p and p["publisher"] != own_publisher else None


def confirmation_problem(trigger: dict, row: dict) -> str | None:
    """Why `row` cannot confirm `trigger`, or None if it can."""
    if row["grade"] not in ("A", "B"):
        return f"grade {row['grade']} never confirms an alert"
    if row["publisher"] == trigger["publisher"]:
        return "same publisher as the trigger"
    trigger_names = [p for p in [find_publisher(trigger["source"])] if p]
    if any(re.search(pat, row["text"] + " " + row["source"], re.I) for p in trigger_names for pat in p["match"]):
        return f"it quotes {trigger['publisher']}, the trigger's publisher"
    if row["first_public"] < trigger["first_public"]:
        return f"published before the grade A trigger ({trigger['id']}), so it does not confirm it"
    if row["weak_date"]:
        p = row["weak_date"]
        return f"its date rests on {p['publisher']} (grade {p['grade']}), so it cannot confirm the alert"
    if not SAFETY_MOVE.search(row["text"]):
        return "it does not report ships moved for safety (sent to shelter, or transits suspended), so it does not confirm the alert"
    return None


def decide_alert(candidates: list[dict]) -> tuple[dict | None, list[dict], dict[str, str]]:
    """(trigger, confirmations, why each other grade B row is not a confirmation), from kept timeline rows."""
    grade_a = sorted((r for r in candidates if r["grade"] == "A" and r["threat_type"] != "other"),
                     key=lambda r: (r["first_public"], r["n"]), reverse=True)
    for trigger in grade_a:
        confirms = [r for r in candidates if r is not trigger and confirmation_problem(trigger, r) is None]
        if confirms:
            why = {r["id"]: f"grade B, but {confirmation_problem(trigger, r)}" for r in candidates
                   if r["grade"] == "B" and r not in confirms}
            return trigger, confirms, why
    return None, [], {r["id"]: "grade B only, no grade A trigger" for r in candidates if r["grade"] == "B"}


def graded(row: dict, table: str, n: int) -> dict:
    e = explain(row.get("source", ""), row.get("source_url", ""))
    return {"id": row["_id"], "n": n, "table": table, "row": row, "text": text_of(row, table), "source": row.get("source", ""),
            "url": row.get("source_url", ""), "first_public": row.get("first_public", "").strip(),
            "publisher": e["publisher"], "grade": e["grade"], "csv_grade": row.get("source_grade", ""),
            "weak_date": None}


def flags_for(kept: dict[str, list[dict]]) -> list[dict]:
    flags = []
    every = [r for t in TABLES for r in kept[t]]
    # look-ahead: the readable copy of an input is dated after the decision time.
    for r in kept["timeline"]:
        copy_date = r["row"].get("source_date", "").strip()[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", copy_date) and copy_date > DECISION_DATE:
            urls = set(re.split(r"[\s;]+", r["url"])) - {""}
            same = [x["id"] for x in every if x is not r and urls & (set(re.split(r"[\s;]+", x["url"])) - {""})]
            text = (f"{r['text']}: first_public {r['first_public']}, but the copy that can be read is dated {copy_date}, after "
                    f"the decision time (basis: {r['row'].get('first_public_basis', '')}). Kept as an input; watch item")
            if same:
                text += f". {', '.join(same)} rest{'s' if len(same) == 1 else ''} on the same copy"
            flags.append({"type": "look-ahead", "id": r["id"], "text": text})
    # date-conflict: the date rests on a weaker publisher than the row's own.
    for r in every:
        p = r["weak_date"]
        if p and RANK[p["grade"]] > RANK[r["grade"]]:
            same = [x["id"] for x in every if x is not r and x["url"] == r["url"] and x["table"] != r["table"]]
            text = (f"{r['text']} ({r['publisher']}, grade {r['grade']}): first_public {r['first_public']} rests on "
                    f"{p['publisher']} (grade {p['grade']}), not on the notice itself, so it cannot confirm the alert")
            if same:
                text += f". {', '.join(same)} is the same notice"
            flags.append({"type": "date-conflict", "id": r["id"], "text": text})
    # weak-source: grade U inputs are leads for a person to check, never alerts or evidence.
    for r in every:
        if r["grade"] == "U":
            flags.append({"type": "weak-source", "id": r["id"],
                          "text": f"{r['text']} ({r['publisher']}, grade U): a lead only; check it at the source before it counts"})
    # grade-mismatch: the registry and the CSV disagree.
    for r in every:
        if r["csv_grade"] and r["csv_grade"] != r["grade"]:
            flags.append({"type": "grade-mismatch", "id": r["id"],
                          "text": f"{r['source']}: graded {r['grade']} by the registry ({r['publisher']}), but the CSV says {r['csv_grade']}"})
    return flags


def build(tables: dict[str, list[dict]] | None = None, generated_at: str | None = None) -> dict:
    tables = load_tables() if tables is None else tables
    kept = {t: [graded(row, t, n) for n, row in enumerate(tables[t], 1) if passes(row, t)] for t in TABLES}
    for t in TABLES:
        for r in kept[t]:
            r["weak_date"] = date_rests_on(r["row"], r["publisher"])
    timeline = kept["timeline"]
    for r in timeline:
        r["threat_type"], r["area"] = classify(r["text"])
    trigger, confirms, why_not = decide_alert(timeline)
    confirm_ids = [r["id"] for r in confirms]

    events = []
    for r in sorted(timeline, key=lambda r: (r["row"]["date"], r["first_public"], r["n"])):
        role = ("alert" if trigger is r else "confirmation" if r["id"] in confirm_ids
                else "watch" if r["grade"] == "B" else "info")
        events.append({
            "id": r["id"], "date": r["row"]["date"], "date_precision": r["row"].get("date_precision", ""),
            "first_public": r["first_public"], "event": r["text"], "threat_type": r["threat_type"], "area": r["area"],
            "source": r["source"], "publisher": r["publisher"], "grade": r["grade"], "url": r["url"],
            "label": LABELS[r["grade"]], "role": role,
        })

    alert = None
    if trigger:
        seconds = " and ".join(f"{c['source']} ({c['publisher']}, grade {c['grade']}, {c['first_public']})" for c in confirms)
        alert = {
            "raised": True, "trigger": trigger["id"], "confirmed_by": confirm_ids,
            "text": (f"Alert raised by {trigger['source']} ({trigger['publisher']}, grade A, {trigger['first_public']}) and "
                     f"confirmed by a second, independent source from a different publisher: {seconds}."),
        }
    watch = [{"id": e["id"], "reason": why_not[e["id"]]} for e in events if e["role"] == "watch"]
    return {
        "schema": "events/1",
        "generated_at": generated_at or utc_now(),
        "decision_time": DECISION_TIME,
        "filter": FILTER,
        "counts": {
            "timeline_rows": len(tables["timeline"]), "timeline_kept": len(kept["timeline"]),
            "port_status_rows": len(tables["port_status"]), "port_status_kept": len(kept["port_status"]),
            "cost_rows": len(tables["cost"]), "cost_kept": len(kept["cost"]),
        },
        "events": events,
        "alert": alert,
        "watch_items": watch,
        "flags": flags_for(kept),
    }


def main(out: Path = OUT) -> int:
    data = build()
    path = out / "events.json"
    write_json(path, data)
    c = data["counts"]
    a = data["alert"]
    print(f"Wrote {shown(path)}: {c['timeline_kept']} of {c['timeline_rows']} timeline rows, "
          f"{c['port_status_kept']} of {c['port_status_rows']} port status rows, {c['cost_kept']} of {c['cost_rows']} cost rows kept.")
    print(f"  Alert: {a['trigger']} confirmed by {', '.join(a['confirmed_by'])}" if a else "  No alert.")
    print(f"  {len(data['watch_items'])} watch items, {len(data['flags'])} flags: "
          + ", ".join(f"{f['type']} {f['id']}" for f in data["flags"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
