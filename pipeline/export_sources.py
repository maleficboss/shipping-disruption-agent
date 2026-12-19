"""export_sources.py: the source registry as the card page shows it.

Run from the repo root:  python pipeline/export_sources.py     (writes data/out/sources.json, docs/INTERFACES.md section 3)

One entry per publisher in pipeline/registry.json, grade A first. Only grade A has can_alert true, and even then an alert
needs a second, independent source (replay_filter.py). `domains` is the publisher's own sites: the HTTPS allowlist a
watcher may fetch from. Sites that only carry copies (hosts) are named in the note, never put on the allowlist.
"""
from __future__ import annotations

import sys
from pathlib import Path

from common import OUT, shown, utc_now, write_json
from grader import GRADES, publishers


def note_for(p: dict) -> str:
    parts = [p["kind"][:1].upper() + p["kind"][1:]]
    if p["note"]:
        parts.append(p["note"])
    unnamed = [h for h in p["hosts"] if h["domain"] not in p["note"]]
    if unnamed:
        parts.append("Copies also read on " + ", ".join(f"{h['domain']} ({h['name']}, {h['note']})" for h in unnamed)
                     + "; they keep this grade")
    return ". ".join(parts)


def build(generated_at: str | None = None) -> dict:
    ordered = sorted(publishers(), key=lambda p: GRADES.index(p["grade"]))  # stable: registry order within a grade
    return {
        "schema": "sources/1",
        "generated_at": generated_at or utc_now(),
        "publishers": [
            {"publisher": p["publisher"], "grade": p["grade"], "domains": list(p["domains"]), "can_alert": p["grade"] == "A",
             "note": note_for(p)}
            for p in ordered
        ],
    }


def main(out: Path = OUT) -> int:
    data = build()
    path = out / "sources.json"
    write_json(path, data)
    count = {g: sum(p["grade"] == g for p in data["publishers"]) for g in GRADES}
    print(f"Wrote {shown(path)}: {len(data['publishers'])} publishers ("
          + ", ".join(f"{n} grade {g}" for g, n in count.items()) + f"); {count['A']} can raise an alert.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
