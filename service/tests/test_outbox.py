"""The last gate: what may be written to the outbox, and the master's answer afterwards."""
import json
import sqlite3
import unittest

from approval_log import sha256
from tests.desk import DeskCase


class OutboxTest(DeskCase):
    def send(self, key="master", version=1, card_id=None):
        return self.call("/api/send", {"card_id": card_id or self.card["card_id"], "card_version": version, "message_id": key})

    def approve_both(self):
        self.assertEqual(self.decide("Ada", "Duty ops manager")[0], 200)
        self.assertEqual(self.decide("Ben", "CSO")[0], 200)

    def files(self):
        return sorted(str(p.relative_to(self.folder)) for p in self.folder.rglob("*") if p.is_file() and not p.name.startswith("log.sqlite"))

    def test_release_needs_every_approval(self):
        self.refused(self.send(), "Awaiting Duty ops manager or Head of network ops + CSO")
        self.decide("Ada", "Duty ops manager")
        self.refused(self.send(), "still needs CSO")
        self.assertEqual(self.files(), [])
        self.decide("Ben", "CSO")
        status, row = self.send()
        self.assertEqual((status, row["decision"], row["send_result"]), (200, "sent", "written to outbox (MVP sends nothing)"))
        self.refused(self.send(), "already released")
        self.refused(self.decide("Ben", "CSO", "edit", edit_text="Too late"), "already released")

    def test_what_is_written(self):
        self.approve_both()
        self.send()
        folder = f"outbox/{self.card['card_id']}_v1"
        self.assertEqual(self.files(), [f"{folder}/master.json", f"{folder}/master.txt", f"{folder}/master_inmarsat_c.txt"])
        text = (self.folder / folder / "master.txt").read_bytes().decode()
        self.assertEqual(text, self.draft("master"))
        details = json.loads((self.folder / folder / "master.json").read_text(encoding="utf-8"))
        self.assertEqual(details["draft_hash"], sha256(text))
        self.assertEqual([(a["approver"], a["role"]) for a in details["approvals"]], [("Ada", "Duty ops manager"), ("Ben", "CSO")])

    def test_an_edit_or_a_rejection_blocks_release(self):
        self.approve_both()
        self.decide("Ben", "CSO", "edit", edit_text="Hold at P2.")
        self.refused(self.send(), "Awaiting")
        self.decide("Ben", "CSO", "reject", draft_text="Hold at P2.")
        self.refused(self.send(), "Rejected by Ben (CSO)")
        for name, role in (("Ada", "Duty ops manager"), ("Ben", "CSO")):
            self.assertEqual(self.decide(name, role, draft_text="Hold at P2.")[0], 200)
        self.assertEqual(self.send()[0], 200)
        self.assertEqual([f.rsplit("/")[-1] for f in self.files()], ["master.json", "master.txt"])  # no short version of an edited text

    def test_old_approvals_do_not_count_for_a_later_version_of_the_same_card(self):
        self.approve_both()
        latest = self.call("/api/card/latest")[1]
        (self.folder / "card_latest.json").write_text(json.dumps({**latest, "version": 3}), encoding="utf-8")
        self.refused(self.send(version=1), "Only the current card")
        self.refused(self.send(version=3), "Awaiting")

    def test_nothing_is_released_after_the_deadline(self):
        self.approve_both()
        self.call("/api/clock", {"replay_time": "2026-03-02T05:59:00Z"})
        self.refused(self.send(), "deadline")

    def test_nothing_is_released_from_a_broken_log(self):
        self.approve_both()
        conn = sqlite3.connect(self.folder / "log.sqlite")
        conn.execute("UPDATE approvals SET approver = 'Someone else' WHERE seq = 1")
        conn.commit()
        conn.close()
        self.refused(self.send(), "log is broken at row 1")

    def test_only_this_cards_messages_can_be_written(self):
        for key in ("../escape", "/tmp/escape", "", None):
            self.refused(self.send(key), "no message called")
        self.refused(self.send(card_id="../../escape"), "Only the current card")
        self.assertEqual(self.files(), [])

    def test_the_master_answers_after_the_release(self):
        self.refused(self.decide("Eve", "Master", "master_accept"), "only after it has been released")
        self.approve_both()
        self.send()
        self.refused(self.decide("Ada", "Duty ops manager", "master_accept"), "Only the master")
        self.refused(self.decide("Eve", "Master", "master_override"), "reason")
        self.refused(self.decide("Eve", "Master", "master_accept", key="port"), "Only the voyage instruction")
        self.assertEqual(self.decide("Eve", "Master", "master_accept")[0], 200)
        status, row = self.decide("Eve", "Master", "master_override", note="Heavy swell at P2; holding further south")
        self.assertEqual((status, row["ack"], row["edit_text"]), (200, "Heavy swell at P2; holding further south", None))
        self.assertEqual(self.state()["master"], {"decision": "master_override", "name": "Eve", "note": "Heavy swell at P2; holding further south"})
        self.assertEqual(self.call("/api/log/verify")[1], {"ok": True, "rows": 5})


if __name__ == "__main__":
    unittest.main()
