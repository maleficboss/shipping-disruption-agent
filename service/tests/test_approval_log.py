"""The log's hash chain and the approval rules, through the same HTTP calls the page makes."""
import sqlite3
import tempfile
import unittest
import urllib.request
from pathlib import Path

import server
from approval_log import ApprovalLog, ZEROS
from tests.desk import DeskCase

BACKUP_FROM = "2026-03-02T01:59:00Z"
DEADLINE = "2026-03-02T05:59:00Z"


class LogTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "log.sqlite"
        self.log = ApprovalLog(self.path)
        with self.log.transaction() as conn:
            for n in range(1, 5):
                self.log.append(conn, card_id="HMZ-1", card_version=1, approver=f"Person {n}", role="CSO", decision="approve")

    def tamper(self, sql):
        conn = sqlite3.connect(self.path)
        conn.execute(sql)
        conn.commit()
        conn.close()

    def test_chain_verifies(self):
        rows = self.log.rows()
        self.assertEqual([r["seq"] for r in rows], [1, 2, 3, 4])
        self.assertEqual(rows[0]["prev_hash"], ZEROS)
        self.assertEqual(rows[3]["prev_hash"], rows[2]["row_hash"])
        self.assertEqual(self.log.verify(), {"ok": True, "rows": 4})

    def test_a_changed_row_is_found(self):
        for sql in ("UPDATE approvals SET approver = 'Someone else' WHERE seq = 3", "UPDATE approvals SET card_version = 2 WHERE seq = 3",
                    "UPDATE approvals SET approver = x'00' WHERE seq = 3"):
            with self.subTest(sql):
                self.tamper(sql)
                self.assertEqual(self.log.verify(), {"ok": False, "broken_at": 3})

    def test_a_deleted_row_is_found_in_the_middle_and_at_the_end(self):
        self.tamper("DELETE FROM approvals WHERE seq = 4")
        self.assertEqual(self.log.verify(), {"ok": False, "broken_at": 4})
        self.tamper("DELETE FROM approvals WHERE seq = 2")
        self.assertEqual(self.log.verify(), {"ok": False, "broken_at": 2})

    def test_an_error_stores_nothing(self):
        with self.assertRaises(RuntimeError), self.log.transaction() as conn:
            self.log.append(conn, card_id="HMZ-1", decision="approve")
            raise RuntimeError("something went wrong")
        self.assertEqual(self.log.verify(), {"ok": True, "rows": 4})

    def test_the_clock_only_moves_forward(self):
        with self.log.transaction() as conn:
            self.assertEqual(self.log.clock(conn), "2026-03-01T23:59:00Z")
            self.log.set_clock(conn, BACKUP_FROM)
            for bad in ("2026-03-02T01:58:00Z", "tomorrow", None):
                with self.assertRaises(ValueError):
                    self.log.set_clock(conn, bad)
        self.assertEqual(self.log.clock(), BACKUP_FROM)


class ServiceTest(DeskCase):
    def test_two_people_approve_and_both_are_logged(self):
        status, row = self.decide("Ada", "Duty ops manager")
        self.assertEqual((status, row["seq"], row["approver"], row["role"]), (200, 1, "Ada", "Duty ops manager"))
        self.assertEqual(row["draft_hash"], server.sha256(self.draft("master")))
        self.refused(self.decide("Ada", "CSO"), "must come from a different person")
        self.assertEqual(self.decide("Ben", "CSO")[0], 200)
        self.assertEqual([x["name"] for x in self.state()["by"]], ["Ada", "Ben"])
        self.assertEqual(self.call("/api/log/verify"), (200, {"ok": True, "rows": 2}))
        self.assertEqual(self.call("/api/health"), (200, {"ok": True, "log_rows": 2}))

    def test_refusals_store_nothing(self):
        self.refused(self.decide("Cy", "Commercial or legal"), "It needs Duty ops manager or Head of network ops + CSO")
        self.refused(self.decide("  ", "CSO"), "needs a named person")
        self.refused(self.decide("Ada", "Duty ops manager", draft_text="Sail through Hormuz"), "text has changed")
        self.refused(self.decide("Ada", "Duty ops manager", decision="sent"), "Unknown decision")
        self.refused(self.decide("Ada", "Duty ops manager", key="nobody"), "no message called")
        self.assertEqual(self.call("/api/log"), (200, []))

    def test_the_server_works_out_the_card_itself(self):
        self.refused(self.decide("Ada", "Duty ops manager", inputs={"rob_t": 150}), "inputs don't give this card")
        self.refused(self.decide("Ada", "Duty ops manager", input_hash="0" * 64), "inputs don't give this card")
        self.refused(self.decide("Ada", "Duty ops manager", card_version=2), "Only the current card")
        self.refused(self.decide("Ada", "Duty ops manager", card_id="HMZ-00000000"), "Only the current card")
        self.assertEqual(self.decide("Ada", "Duty ops manager", inputs={"no_such_input": 1})[0], 400)

    def test_head_of_network_ops_waits_two_hours(self):
        self.refused(self.decide("Dee", "Head of network ops"), "can approve from 2026-03-02 01:59 UTC")
        self.assertEqual(self.call("/api/clock", {"replay_time": BACKUP_FROM}), (200, {"replay_time": BACKUP_FROM}))
        self.assertEqual(self.decide("Dee", "Head of network ops")[1]["replay_time"], BACKUP_FROM)
        self.refused(self.call("/api/clock", {"replay_time": "2026-03-01T23:59:00Z"}), "only moves forward")

    def test_nobody_approves_after_the_deadline(self):
        self.call("/api/clock", {"replay_time": DEADLINE})
        self.refused(self.decide("Ada", "Duty ops manager"), "deadline")

    def test_an_edit_clears_approvals_and_needs_them_again(self):
        self.decide("Ada", "Duty ops manager")
        self.assertEqual(self.decide("Ben", "CSO", "edit", edit_text="Hold at P2.\nReport at noon.")[0], 200)
        self.assertEqual(self.state(), {"by": [], "rejected": None, "text": "Hold at P2.\nReport at noon.", "sent": False, "master": None})
        self.refused(self.decide("Ada", "Duty ops manager"), "text has changed")
        row = self.decide("Ada", "Duty ops manager", draft_text="Hold at P2.\nReport at noon.")[1]
        self.assertEqual(row["draft_hash"], server.sha256("Hold at P2.\nReport at noon."))

    def test_a_superseded_version_takes_no_decisions(self):
        log = self.server.RequestHandlerClass.desk.log
        with log.transaction() as conn:
            log.append(conn, card_id=self.card["card_id"], card_version=1, approver="monitor", role="system", decision="superseded")
        self.refused(self.decide("Ada", "Duty ops manager"), "was superseded")

    def test_only_local_json_requests_and_shared_folders(self):
        self.assertEqual(self.call("/api/decision", {}, {"Content-Type": "text/plain"})[0], 400)
        self.assertEqual(self.call("/api/health", headers={"Host": "evil.example"})[0], 403)
        for path in ("/.git/config", "/service/server.py", "/web/../.git/config", "/%2e%2e/etc/passwd", "/web/%2e%2e/service/README.md", "/README.md"):
            with self.subTest(path):
                self.assertEqual(self.call(path)[0], 404)
        with urllib.request.urlopen(self.url + "/web/drafts.js") as reply:
            self.assertEqual(reply.headers.get_content_type(), "text/javascript")


if __name__ == "__main__":
    unittest.main()
