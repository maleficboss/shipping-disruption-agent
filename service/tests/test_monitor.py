"""A changed input issues a new card version, and no approval carries over to it."""
import json
import unittest

from monitor import CARD_FIELDS, Monitor, Problem
from tests.desk import DeskCase

SHIP = {"ship": "MV Scenario Express", "report_time_utc": "2026-03-01T23:59:00Z", "position": "P2", "speed_kn": 14, "rob_t": 600}


class MonitorTest(DeskCase):
    def setUp(self):
        super().setUp()
        self.latest, self.fleet, self.facts = (self.folder / n for n in ("card_latest.json", "fleet_state.json", "overrides.json"))
        self.monitor = Monitor(self.server.RequestHandlerClass.desk.log, self.latest, self.fleet, self.facts)

    def record(self, facts):
        self.facts.write_text(json.dumps(facts), encoding="utf-8")
        return self.monitor.check()

    def report(self, **changes):
        self.fleet.write_text(json.dumps({"schema": "fleet/1", "ships": [{**SHIP, **changes}]}), encoding="utf-8")
        return self.monitor.check()

    def approve_both(self, version):
        self.assertEqual(self.decide("Ada", "Duty ops manager", card_version=version)[0], 200)
        self.assertEqual(self.decide("Ben", "CSO", card_version=version)[0], 200)

    def send(self, version):
        return self.call("/api/send", {"card_id": self.card["card_id"], "card_version": version, "message_id": "master"})

    def test_the_first_card_is_the_worked_example(self):
        card = self.record({})
        self.assertEqual((card["card_id"], card["version"], card["supersedes"], card["reason"]), ("HMZ-FA7D2F0F", 1, None, "first card"))
        stored = json.loads(self.latest.read_text(encoding="utf-8"))
        self.assertEqual(tuple(stored), ("schema", "generated_at", *CARD_FIELDS))
        self.assertEqual((stored["plan_total_usd"], stored["inputs"]), (7116807, {}))
        self.assertIsNone(self.monitor.check())
        self.assertIsNone(self.report())  # a ship report that says the same changes nothing
        self.assertEqual(self.call("/api/card/latest")[1], stored)

    def test_a_port_confirmation_issues_version_2_and_lapses_the_approvals(self):
        self.record({})
        self.approve_both(1)
        card = self.record({"port_confirmed": True})
        self.assertEqual((card["version"], card["supersedes"], card["reason"]), (2, "HMZ-FA7D2F0F", "port_confirmed is now true (overrides.json)"))
        self.assertEqual([(s["option"], s["cost_usd"]) for s in card["steps"]], [("divert", 6813931)])
        self.refused(self.send(1), f"Only the current card can be acted on: {card['card_id']} version 2")
        last = self.call("/api/log")[1][-1]
        self.assertEqual((last["decision"], last["card_version"], last["approver"]), ("superseded", 1, "monitor"))
        self.assertEqual(self.call("/api/log/verify")[1], {"ok": True, "rows": 3})

    def test_going_back_gives_the_same_card_id_but_not_the_old_approvals(self):
        self.record({})
        self.approve_both(1)
        self.record({"port_confirmed": True})
        card = self.record({})
        self.assertEqual((card["card_id"], card["version"], card["reason"]), ("HMZ-FA7D2F0F", 3, "port_confirmed is back to its default (overrides.json)"))
        self.refused(self.send(3), "Awaiting")
        self.approve_both(3)
        self.assertEqual(self.send(3)[0], 200)

    def test_putting_an_old_card_file_back_revives_nothing(self):
        self.record({})
        self.approve_both(1)
        old = self.latest.read_bytes()
        self.record({"port_confirmed": True})
        self.latest.write_bytes(old)
        self.refused(self.send(1), "has lapsed")
        self.facts.write_text("{}", encoding="utf-8")
        self.assertEqual(self.monitor.check()["version"], 2)  # nothing was ever logged for the first version 2
        self.refused(self.send(2), "Awaiting")

    def test_newly_listed_ports_leave_no_pick_and_are_marked_look_ahead(self):
        self.record({})
        card = self.record({"extra_listed_ports": ["Sohar", "Duqm", "Salalah"]})
        self.assertEqual((card["pick"], card["plan_total_usd"]), (None, None))
        self.assertIn("Look-ahead", card["reason"])

    def test_the_ship_report_feeds_the_card(self):
        self.record({})
        card = self.report(rob_t=150)
        self.assertEqual((card["inputs"], card["pick"], card["reason"]), ({"rob_t": 150}, None, "rob_t is now 150 (fleet_state.json)"))
        self.assertEqual(self.report(speed_kn=16)["inputs"], {})  # no burn figure for 16 kn, so the speed is left alone
        card = self.report(position=None)
        self.assertEqual([s["option"] for s in card["steps"]], ["escalate"])

    def test_a_wrong_file_changes_nothing(self):
        self.record({})
        before = self.latest.read_bytes()
        for facts in ({"port_confirmd": True}, {"rob_t": 900}, {"port_confirmed": "yes"}, {"extra_listed_ports": ["Salala"]}, ["port_confirmed"]):
            with self.subTest(facts), self.assertRaises(Problem):
                self.record(facts)
        self.facts.write_text("{ broken", encoding="utf-8")
        with self.assertRaises(Problem):
            self.monitor.check()
        self.facts.unlink()
        with self.assertRaisesRegex(Problem, "look-ahead"):
            self.report(report_time_utc="2026-03-02T08:00:00Z")
        with self.assertRaisesRegex(Problem, "ROB VLSFO: missing"):
            self.report(rob_t=None, flags=["ROB VLSFO: missing"])
        self.assertEqual(self.latest.read_bytes(), before)
        self.assertEqual(self.call("/api/log")[1], [])


if __name__ == "__main__":
    unittest.main()
