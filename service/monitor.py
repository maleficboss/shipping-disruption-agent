"""monitor.py: issues a new card version when the ship report or a fact the ops desk recorded changes the card.

Run from the repo root, beside service/server.py:
  python service/monitor.py --once     one check
  python service/monitor.py            a check every 10 seconds, until Ctrl+C

It reads data/out/fleet_state.json (the ship's last report, if there is one) and service/overrides.json (facts recorded
by hand, such as {"port_confirmed": true}). A new version lapses every approval of the one before. It approves and
releases nothing. If a file is wrong, the current card stays and the monitor says what to fix.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from approval_log import ApprovalLog, lapsed
from server import BadRequest, ROOT, SERVICE, first_card, run_card

FACTS = ("port_confirmed", "salalah_full", "reefer_confirmed_ports", "bunker_unavailable_ports", "fujairah_bunker_fm",
         "cso_accepts_high_risk", "extra_listed_ports")  # the model's own switch names
SPEEDS = (14, 18)  # kn; the only speeds the model has a fuel burn for
CARD_FIELDS = ("card_id", "version", "supersedes", "reason", "model_version", "input_hash", "inputs", "pick", "pick_option",
               "steps", "plan_total_usd", "timeline")  # INTERFACES section 5, after schema and generated_at


class Problem(Exception):
    """An input file can't be used. The text says which one and why."""


def read_json(path: Path) -> dict:
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as err:
        raise Problem(f"{path.name} isn't valid JSON ({err})") from None
    if not isinstance(content, dict):
        raise Problem(f"{path.name} must hold a JSON object")
    return content


class Monitor:
    def __init__(self, log: ApprovalLog, latest: Path = ROOT / "data/out/card_latest.json", fleet: Path = ROOT / "data/out/fleet_state.json",
                 overrides: Path = SERVICE / "overrides.json"):
        self.log, self.latest, self.fleet, self.overrides = log, latest, fleet, overrides

    def inputs(self, clock: str) -> dict:
        """The card's inputs as the two files have them now. Anything they don't mention keeps the model's default."""
        inputs = {}
        if self.fleet.exists():
            try:
                ship = read_json(self.fleet)["ships"][0]
                if ship.get("flags"):
                    raise Problem(f"{self.fleet.name}: the ship's report is incomplete ({'; '.join(ship['flags'])})")
                reported = ship["report_time_utc"]
                inputs = {"position": ship["position"], "rob_t": ship["rob_t"]}
                if ship["speed_kn"] in SPEEDS:
                    inputs["speed_kn"] = ship["speed_kn"]
            except (KeyError, IndexError, TypeError) as err:
                raise Problem(f"{self.fleet.name} doesn't have the shape in INTERFACES section 4 ({err!r})") from None
            if reported > clock:
                raise Problem(f"{self.fleet.name}: the report of {reported} is later than the replay clock ({clock}), so it is look-ahead")
        facts = read_json(self.overrides) if self.overrides.exists() else {}
        unknown = sorted(set(facts) - set(FACTS))
        if unknown:
            raise Problem(f"{self.overrides.name}: unknown fact {', '.join(unknown)}. Use one of: {', '.join(FACTS)}")
        return {**inputs, **facts}

    def reason(self, old: dict, new: dict) -> str:
        """Names what changed and the file it came from."""
        changes = []
        for key in {**old, **new}:
            if old.get(key) != new.get(key) or (key in old) != (key in new):
                value = f"is now {json.dumps(new[key])}" if key in new else "is back to its default"
                changes.append(f"{key} {value} ({(self.overrides if key in FACTS else self.fleet).name})")
        text = "; ".join(changes) or "issued again, because the version on file had already lapsed"
        return text + (". Look-ahead: uses ports listed after the decision time" if new.get("extra_listed_ports") else "")

    def check(self) -> dict | None:
        """One pass. Returns the new card version, or None if the current one still stands."""
        with self.log.transaction() as conn:
            try:
                card = run_card(self.inputs(self.log.clock(conn)))
            except BadRequest as err:
                raise Problem(f"{self.overrides.name} or {self.fleet.name}: {err}") from None
            on_file = self.latest.exists()
            old = read_json(self.latest) if on_file else first_card()
            rows = self.log.rows(conn)
            if old["input_hash"] == card["input_hash"] and not lapsed(rows, old["card_id"], old["version"]):
                if not on_file:
                    self.write(old)
                return None if on_file else old
            # Never reuse a version number, even if the file was put back to an older one: old approvals would count again.
            version = max([old["version"], *(r["card_version"] or 0 for r in rows)]) + 1
            new = {**card, "version": version, "supersedes": old["card_id"], "reason": self.reason(old["inputs"], card["inputs"])}
            self.log.append(conn, card_id=old["card_id"], card_version=old["version"], model_version=old["model_version"], input_hash=old["input_hash"],
                            approver="monitor", role="system", decision="superseded", ack=f"replaced by {new['card_id']} version {version}: {new['reason']}")
            self.log.note_missed_deadline(conn, new)  # the model fixes the deadline, so a card issued after it is already late
            self.write(new)
            return new

    def write(self, card: dict) -> None:
        content = {"schema": "card/1", "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **{k: card[k] for k in CARD_FIELDS}}
        draft = self.latest.with_suffix(".tmp")
        draft.write_bytes((json.dumps(content, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.replace(draft, self.latest)  # the server never sees a half-written card


def describe(card: dict) -> str:
    plan = f"{card['pick']}, USD {card['plan_total_usd']:,}" if card["pick"] else "no pick: people must decide"
    return f"{card['card_id']} version {card['version']} issued ({card['reason']}). {plan}." + (" Earlier approvals lapsed." if card["supersedes"] else "")


def main() -> int:
    parser = argparse.ArgumentParser(description="Issues a new card version when an input changes")
    parser.add_argument("--once", action="store_true", help="check once and stop")
    once, monitor, said = parser.parse_args().once, Monitor(ApprovalLog(SERVICE / "approvals.sqlite")), None
    while True:
        try:
            card, failed = monitor.check(), False
            text = describe(card) if card else "No change: the current card stands."
        except Problem as err:
            text, failed = f"Card not updated. {err}.", True
        if text != said:  # in a loop, say each thing once
            print(text, flush=True)
        said = text
        if once:
            return int(failed)
        time.sleep(10)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped.")
