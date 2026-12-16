"""noon_report.py: reads a ship's position report (noon or special) and writes data/out/fleet_state.json.

Run from the repo root:  python service/noon_report.py [report.txt]     (no file name: the sample report)
Only the lines it knows are read, and only in the form it expects; everything else in the report is ignored. A line that is
missing, unreadable or given twice leaves its value empty and adds a flag, and then neither the page nor the monitor uses the
report. Nothing is guessed.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from approval_log import DECISION_TIME

SERVICE = Path(__file__).resolve().parent
ROOT = SERVICE.parent
SAMPLE = SERVICE / "tests/fixtures/noon_report_sample.txt"
POSITIONS = {"P1": (24.5, 58.5), "P2": (20.0, 62.0), "H1": (21.5, 61.0)}  # the places the model knows; a test compares them with it
MATCH_NM = 30  # further than this from every known place, the position is null and the card escalates (assumed)
STALE_HOURS = 24  # assumed; INTERFACES section 4
EARTH_NM = 3440.065  # mean radius
UTC = "%Y-%m-%dT%H:%M:%SZ"

# What each line must look like, after its label.
LINES = {
    "VESSEL": r"(?P<ship>[A-Z0-9 .'-]+)",
    "DATE/TIME (UTC)": r"(?P<date>\d{4}-\d{2}-\d{2}) (?P<time>\d{4})",
    "POSITION": r"LAT (?P<lat_d>\d{2})-(?P<lat_m>[0-5]\d(\.\d+)?)(?P<ns>[NS]) LONG (?P<lon_d>\d{3})-(?P<lon_m>[0-5]\d(\.\d+)?)(?P<ew>[EW])",
    "SPEED (AVG LAST 24H)": r"(?P<speed>\d+(\.\d+)?) KN",
    "ROB VLSFO": r"(?P<rob>\d+(\.\d+)?) MT",
}


def distance_nm(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance (haversine) between two (lat, lon) points in degrees."""
    (lat1, lon1), (lat2, lon2) = [tuple(map(radians, p)) for p in (a, b)]
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_NM * asin(sqrt(h))


def number(text: str) -> int | float:
    value = float(text)
    return int(value) if value.is_integer() else value


def read_lines(text: str) -> tuple[dict, list[str]]:
    """The values found on the known lines, and a flag for each line that can't be used."""
    found, flags = {}, []
    for label, pattern in LINES.items():
        values = [line.split(":", 1)[1].strip() for line in text.upper().splitlines() if line.split(":", 1)[0].strip() == label and ":" in line]
        match = re.fullmatch(pattern, values[0]) if len(values) == 1 else None
        if match:
            found[label] = match
        else:
            flags.append(f"{label}: " + ("missing" if not values else "given more than once" if len(values) > 1 else f"can't read '{values[0][:60]}'"))
    return found, flags


def parse(text: str, source_file: str) -> dict:
    """One ship, in the shape of INTERFACES section 4."""
    found, flags = read_lines(text)
    time = lat = lon = place = nearest = age = None
    if when := found.get("DATE/TIME (UTC)"):
        try:
            time = datetime.strptime(f"{when['date']} {when['time']}", "%Y-%m-%d %H%M")
            age = round((datetime.strptime(DECISION_TIME, UTC) - time).total_seconds() / 3600, 2)
        except ValueError:
            flags.append(f"DATE/TIME (UTC): no such time as {when['date']} {when['time']}")
    if at := found.get("POSITION"):
        lat = round((int(at["lat_d"]) + float(at["lat_m"]) / 60) * (1 if at["ns"] == "N" else -1), 4)
        lon = round((int(at["lon_d"]) + float(at["lon_m"]) / 60) * (1 if at["ew"] == "E" else -1), 4)
        if abs(lat) > 90 or abs(lon) > 180:
            flags.append(f"POSITION: {lat}, {lon} isn't a place on Earth")
            lat = lon = None
        else:
            nearest, place = min((distance_nm((lat, lon), point), name) for name, point in POSITIONS.items())
            place = place if nearest <= MATCH_NM else None
    ship, speed, rob = found.get("VESSEL"), found.get("SPEED (AVG LAST 24H)"), found.get("ROB VLSFO")
    return {
        "ship": ship["ship"].title().replace("Mv ", "MV ", 1) if ship else None,
        "report_type": "special position report" if text.lstrip().upper().startswith("SPECIAL") else "noon report",
        "report_time_utc": time.strftime(UTC) if time else None,
        "lat": lat, "lon": lon, "position": place, "position_match_nm": None if nearest is None else round(nearest, 1),
        "speed_kn": number(speed["speed"]) if speed else None, "rob_t": number(rob["rob"]) if rob else None,
        "age_hours_at_decision": age, "stale": age is None or age > STALE_HOURS, "flags": flags, "source_file": source_file,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Reads a ship's position report into data/out/fleet_state.json")
    parser.add_argument("report", nargs="?", type=Path, default=SAMPLE)
    path = parser.parse_args().report.resolve()
    ship = parse(path.read_text(encoding="utf-8"), path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name)
    state = {"schema": "fleet/1", "generated_at": datetime.now(timezone.utc).strftime(UTC), "ships": [ship]}
    (ROOT / "data/out/fleet_state.json").write_bytes((json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    place = ship["position"] or ("outside the route table" if ship["lat"] is not None else "unknown position")
    print(f"{ship['ship']}: {place}, {ship['speed_kn']} kn, {ship['rob_t']} t on board, {ship['report_time_utc']}, {ship['age_hours_at_decision']} h before the decision time")
    for flag in ship["flags"]:
        print(f"FLAG  {flag}")
    if ship["flags"]:
        print("The page and the monitor won't use this report until it is corrected.")
    return int(bool(ship["flags"]))


if __name__ == "__main__":
    raise SystemExit(main())
