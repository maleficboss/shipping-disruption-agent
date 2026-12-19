"""grader.py: grades a source by its publisher, using pipeline/registry.json.

Run from the repo root:  python pipeline/grader.py
It grades every row of the CSVs in data/context/ that name a source and prints each row whose grade differs from the
CSV's own source_grade. Those rows get a grade-mismatch flag when they reach events.json or ports.json.

How a source is graded, in this order:
1. The publisher is the first registered publisher named in the source text, before any of the words "citing",
   "quoting", "according to", "summarising" or "date from". So "Wikipedia citing UKMTO" is Wikipedia, and
   "Hapag-Lloyd news; date from Arab News" is Hapag-Lloyd. "Lloyd's List via Boston Report" names Lloyd's List as the
   publisher and the Boston Report as the host of the copy.
2. If the text names no registered publisher, the URL's domain decides, using each publisher's own domains.
3. Otherwise the publisher is unknown and the grade is U.
4. A grade A publisher whose link is on a site that is neither its own nor a known host of its copies is graded U:
   an unlisted copy of an official advisory is a lead until it is read on the publisher's own site (design doc D9).
"""
from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from common import FILES, PIPELINE, read_rows

REGISTRY = PIPELINE / "registry.json"
GRADES = ("A", "B", "C", "U")
# Words after which a name is a cited source, not the publisher.
CITED_AFTER = re.compile(r"\b(citing|quoting|according to|summari[sz]ing|date from)\b", re.I)


@lru_cache(maxsize=None)
def load_registry(path: Path = REGISTRY) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    for p in data["publishers"]:
        p["_patterns"] = [re.compile(m, re.I) for m in p["match"]]
    return data


def publishers() -> list[dict]:
    return load_registry()["publishers"]


def domain_of(url: str) -> str:
    """The bare domain of one URL: lower case, no scheme, port or leading www."""
    host = urlparse(url.strip()).hostname or ""
    return host.lower().removeprefix("www.")


def domains_in(url_field: str) -> list[str]:
    """Every domain in a CSV url field, which can hold several links separated by semicolons or spaces."""
    return [d for d in (domain_of(u) for u in re.split(r"[\s;]+", url_field or "") if u.strip()) if d]


def _on(domain: str, listed: str) -> bool:
    return domain == listed or domain.endswith("." + listed)


def _named(text: str) -> list[tuple[int, dict]]:
    """(position, publisher) for each registered publisher named in `text`, first-named first, ignoring names after
    "citing" and similar words."""
    text = text or ""
    cut = CITED_AFTER.search(text)
    head = text[: cut.start()] if cut else text
    found = []
    for p in publishers():
        starts = [m.start() for m in (pattern.search(head) for pattern in p["_patterns"]) if m]
        if starts:
            found.append((min(starts), p))
    return sorted(found, key=lambda x: x[0])


def named_publishers(text: str) -> list[dict]:
    return [p for _, p in _named(text)]


def find_publisher(text: str) -> dict | None:
    """The registered publisher named first in `text`, or None."""
    named = _named(text)
    return named[0][1] if named else None


def publisher_for_domain(domain: str) -> dict | None:
    for p in publishers():
        if any(_on(domain, d) for d in p["domains"]):
            return p
    return None


def host_name(domain: str) -> str | None:
    """Who runs a site that carries copies: a registered host, or another publisher's own site."""
    for p in publishers():
        for h in p["hosts"]:
            if _on(domain, h["domain"]):
                return h["name"]
    owner = publisher_for_domain(domain)
    return owner["publisher"] if owner else None


def explain(source_text: str, url: str = "") -> dict:
    """The grade with its reasons: publisher, grade, how it was found, and the host if the link is not the publisher's own."""
    domains = domains_in(url)
    named = _named(source_text)
    p, how = (named[0][1], "text") if named else (None, "domain")
    if p is None:
        p = next((x for x in map(publisher_for_domain, domains) if x), None)
    if p is None:
        name = (source_text or "").strip() or (domains[0] if domains else "unknown")
        return {"publisher": name, "grade": "U", "found_by": "none", "host": None, "note": "publisher not in the registry"}
    # "X via Y": names after "via" carried X's copy (hosts); other names before it are a second source in the same row.
    via = re.search(r"\bvia\b", source_text[named[0][0]:], re.I) if named else None
    via_at = named[0][0] + via.start() if via else len(source_text or "")
    also = [q for pos, q in named[1:] if pos < via_at]
    own = [d for d in domains if any(_on(d, x) for x in p["domains"])]
    hosted = [d for d in domains if d not in own and any(_on(d, h["domain"]) for h in p["hosts"])]
    # A link to another publisher the text names (two sources in one row) is that publisher's own copy, not a host.
    others_own = [d for d in domains if d not in own and d not in hosted and any(_on(d, x) for q in also for x in q["domains"])]
    other = [d for d in domains if d not in own and d not in hosted and d not in others_own]
    host = (hosted or other or [None])[0]
    out = {"publisher": p["publisher"], "grade": p["grade"], "found_by": how, "host": host, "note": ""}
    notes = []
    if host:
        notes.append(f"copy hosted on {host}" + (f" ({host_name(host)})" if host_name(host) else ""))
    if also:
        notes.append("also names " + ", ".join(f"{q['publisher']} (grade {q['grade']})" for q in also))
    out["note"] = "; ".join(notes)
    if p["grade"] == "A" and domains and not own and not hosted:
        out["grade"] = "U"
        out["note"] = f"{p['publisher']} named, but linked from {host}, which is not its own site or a known host: a lead until read at the source"
    return out


def grade(source_text: str, url: str = "") -> tuple[str, str]:
    """(publisher, grade) for a source. An unknown publisher is grade U."""
    e = explain(source_text, url)
    return e["publisher"], e["grade"]


def graded_rows() -> list[dict]:
    """Every row of every CSV that has a source column, graded."""
    out = []
    for key, (name, _) in FILES.items():
        for row in read_rows(key):
            e = explain(row.get("source", ""), row.get("source_url", ""))
            out.append({"file": name, "id": row["_id"], "source": row.get("source", ""), "url": row.get("source_url", ""),
                        "csv_grade": row.get("source_grade", ""), **e})
    return out


def mismatches(rows: list[dict] | None = None) -> list[dict]:
    """Rows whose computed grade differs from the CSV's source_grade. Rows with no source and no grade are gaps, not mismatches."""
    rows = graded_rows() if rows is None else rows
    return [r for r in rows if r["csv_grade"] and r["csv_grade"] != r["grade"]]


def main() -> int:
    rows = graded_rows()
    sourced = [r for r in rows if r["source"].strip()]
    print(f"Graded {len(sourced)} rows that name a source, across {len(FILES)} CSVs in data/context/.")
    for g in GRADES:
        names = sorted({r["publisher"] for r in sourced if r["grade"] == g})
        print(f"  grade {g}: {len(names)} publishers: {', '.join(names)}")
    unknown = [r for r in sourced if r["found_by"] == "none"]
    if unknown:
        print("Not in the registry (graded U):")
        for r in unknown:
            print(f"  {r['file']} {r['id']}: {r['source']!r} (CSV grade {r['csv_grade'] or 'blank'})")
    bad = mismatches(rows)
    print(f"Grade mismatches against the CSVs' source_grade: {len(bad)}")
    for r in bad:
        print(f"  {r['file']} {r['id']}: {r['source']!r} is {r['publisher']}, grade {r['grade']}; the CSV says {r['csv_grade']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
