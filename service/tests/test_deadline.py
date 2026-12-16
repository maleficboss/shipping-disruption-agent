"""Past the decision deadline nothing can be approved or released, and the miss is logged once."""
import unittest

from monitor import Monitor
from tests.desk import DeskCase

BACKUP_FROM, DEADLINE = "2026-03-02T01:59:00Z", "2026-03-02T05:59:00Z"


class DeadlineTest(DeskCase):
    def clock(self, time):
        self.assertEqual(self.call("/api/clock", {"replay_time": time}), (200, {"replay_time": time}))

    def missed(self):
        return [r for r in self.call("/api/log")[1] if r["decision"] == "missed_deadline"]

    def send(self, version=1):
        return self.call("/api/send", {"card_id": self.card["card_id"], "card_version": version, "message_id": "master"})

    def approve_both(self):
        self.assertEqual(self.decide("Ada", "Duty ops manager")[0], 200)
        self.assertEqual(self.decide("Ben", "CSO")[0], 200)

    def test_the_backup_approver_waits_two_hours(self):
        self.refused(self.decide("Cy", "Head of network ops"), "can approve from 2026-03-02 01:59 UTC")
        self.clock(BACKUP_FROM)
        self.assertEqual(self.decide("Cy", "Head of network ops")[0], 200)
        self.assertEqual(self.missed(), [])

    def test_a_missed_deadline_is_logged_once_and_stops_everything(self):
        self.decide("Ada", "Duty ops manager")
        self.clock("2026-03-02T05:58:00Z")
        self.assertEqual(self.missed(), [])
        self.clock(DEADLINE)
        self.clock("2026-03-02T07:00:00Z")
        (row,) = self.missed()
        self.assertEqual((row["card_version"], row["message_id"], row["role"], row["replay_time"]), (1, "master", "system", DEADLINE))
        self.assertIn("CSO alert", row["send_result"])
        self.refused(self.decide("Ben", "CSO"), "deadline (2026-03-02 05:59 UTC) has passed")
        self.refused(self.send(), "Not released")
        self.assertTrue(self.call("/api/log/verify")[1]["ok"])

    def test_approved_but_not_released_in_time_is_still_a_miss(self):
        self.approve_both()
        self.clock(DEADLINE)
        self.assertEqual(len(self.missed()), 1)
        self.refused(self.send(), "has passed, so nothing can be released")
        self.assertFalse((self.folder / "outbox").exists())

    def test_no_miss_when_the_instruction_went_out_in_time(self):
        self.approve_both()
        self.assertEqual(self.send()[0], 200)
        self.clock(DEADLINE)
        self.assertEqual(self.missed(), [])
        self.assertEqual(self.decide("Di", "Master", "master_accept")[0], 200)  # the master may still answer

    def test_a_card_issued_after_the_deadline_is_late_from_the_start(self):
        facts = self.folder / "overrides.json"
        monitor = Monitor(self.server.RequestHandlerClass.desk.log, self.folder / "card_latest.json", self.folder / "fleet_state.json", facts)
        monitor.check()
        self.clock(DEADLINE)
        facts.write_text('{"port_confirmed": true}', encoding="utf-8")
        monitor.check()
        self.assertEqual([r["card_version"] for r in self.missed()], [1, 2])


if __name__ == "__main__":
    unittest.main()
