"""common.py: paths, the decision time and CSV reading shared by the pipeline scripts.

Nothing here decides anything. It only knows where the files are, how each CSV's rows are numbered, and how the
generated JSON is written (UTF-8, 2-space indent, keys in the order given; docs/INTERFACES.md).
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent
ROOT = PIPELINE.parent
CONTEXT = ROOT / "data/context"
OUT = ROOT / "data/out"

# The replay's decision time. A test checks it against DECISION_TIME in model/card_model.js.
DECISION_TIME = "2026-03-01T23:59:00Z"
DECISION_DATE = DECISION_TIME[:10]

# Every CSV in data/context/ that names a source, with the prefix its row ids use (INTERFACES section 1:
# the first data row of the timeline is T01). Answer-key rows keep their own action_id (AK01 ...).
FILES = {
    "timeline": ("hormuz_event_timeline.csv", "T"),
    "port_status": ("port_status_by_date.csv", "PS"),
    "cost": ("cost_sheet.csv", "C"),
    "answer_key": ("answer_key.csv", "AK"),
    "ports": ("ports.csv", "P"),
    "vessel": ("vessel_profile.csv", "V"),
}


def read_rows(key: str, folder: Path = CONTEXT) -> list[dict]:
    """The rows of one CSV, each with an `_id` such as T01, in file order."""
    name, prefix = FILES[key]
    with open(folder / name, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for n, row in enumerate(rows, 1):
        row["_id"] = row.get("action_id") or f"{prefix}{n:02d}"
    return rows


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def shown(path: Path) -> str:
    """A path as the person running the script would type it: relative to the repo root when it is inside it."""
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
