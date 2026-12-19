"""The replay filter keeps only what was public at the decision time and marked as an input, and the alert rule holds."""
import json
import re
import unittest

from common import DECISION_DATE, OUT, read_rows
from grader import publishers
from replay_filter import TABLES, build, passes

DATA = build(generated_at="2026-12-19T00:00:00Z")
EVENTS = {e["id"]: e for e in DATA["events"]}
UKMTO = "https://www.ukmto.org/-/media/ukmto/products/x.pdf"


def row(n, source, url, event, grade, fp="2026-03-01", basis="date of the cited source"):
    return {"_id": f"T{n:02d}", "date": fp, "date_precision": "day", "event": event, "source": source, "source_grade": grade,
            "source_url": url, "source_date": fp, "first_public": fp, "first_public_basis": basis, "replay_use": "input", "note": ""}


def replay(*timeline):
    return build({"timeline": list(timeline), "port_status": [], "cost": [], "answer_key": []}, generated_at="x")


MAERSK = row(2, "Maersk advisory", "https://www.maersk.com/x", "Maersk suspends all vessel crossings of the Strait of Hormuz", "B")


class CountsTest(unittest.TestCase):
    def test_the_three_counts(self):
        self.assertEqual(DATA["counts"], {"timeline_rows": 65, "timeline_kept": 16, "port_status_rows": 25, "port_status_kept": 13,
                                          "cost_rows": 43, "cost_kept": 15})

    def test_the_kept_timeline_rows_are_t01_to_t07_and_t10_to_t18(self):
        expected = [f"T{n:02d}" for n in [*range(1, 8), *range(10, 19)]]
        self.assertEqual([e["id"] for e in DATA["events"]], expected)

    def test_only_the_seven_answer_key_inputs_pass(self):
        self.assertEqual([r["_id"] for r in read_rows("answer_key") if passes(r, "answer_key")], [f"AK{n:02d}" for n in range(1, 8)])


class ReplayRuleTest(unittest.TestCase):
    def test_no_kept_row_was_public_after_the_decision_date(self):
        for t in TABLES:
            for r in read_rows(t):
                if passes(r, t):
                    self.assertRegex(r["first_public"], r"^\d{4}-\d{2}-\d{2}$", r["_id"])
                    self.assertLessEqual(r["first_public"], DECISION_DATE, r["_id"])
        for e in DATA["events"]:
            self.assertLessEqual(e["first_public"], DECISION_DATE, e["id"])

    def test_no_answer_key_or_context_row_is_kept(self):
        for t in TABLES:
            for r in read_rows(t):
                use = r.get("use", "") if t == "answer_key" else r["replay_use"]
                if passes(r, t):
                    self.assertTrue(use.startswith("input"), f"{r['_id']} is {use!r}")

    def test_the_output_names_no_row_that_failed_the_filter(self):
        # Covers the scoring rows of answer_key.csv: none may appear anywhere in events.json, not even in a flag.
        text = json.dumps(DATA)
        for t in TABLES:
            for r in read_rows(t):
                if not passes(r, t):
                    self.assertIsNone(re.search(rf"\b{r['_id']}\b", text), f"{r['_id']} failed the filter but appears in the output")

    def test_a_row_without_a_full_first_public_date_fails(self):
        for fp in ("", "2026-03", "2026-05 (n", "2026-03-02"):
            self.assertFalse(passes({"first_public": fp, "replay_use": "input"}, "timeline"), fp)
        self.assertTrue(passes({"first_public": "2026-03-01", "replay_use": "input"}, "timeline"))


class AlertTest(unittest.TestCase):
    def test_the_trigger_is_jmic_update_001_grade_a(self):
        a = DATA["alert"]
        self.assertTrue(a["raised"])
        self.assertEqual(a["trigger"], "T10")
        t = EVENTS["T10"]
        self.assertEqual((t["grade"], t["publisher"], t["role"], t["first_public"]), ("A", "JMIC", "alert", "2026-03-01"))
        self.assertTrue(t["source"].startswith("JMIC Update 001"))

    def test_every_confirmation_is_independent_of_the_trigger(self):
        a = DATA["alert"]
        trigger = EVENTS[a["trigger"]]
        carriers = {p["publisher"] for p in publishers() if p["kind"] == "carrier"}
        self.assertTrue(a["confirmed_by"])
        for c in map(EVENTS.get, a["confirmed_by"]):
            self.assertNotEqual(c["publisher"], trigger["publisher"], c["id"])
            self.assertNotIn("JMIC", c["event"] + c["source"], c["id"])
            self.assertEqual(c["role"], "confirmation")
            self.assertIn(c["publisher"], carriers)
            self.assertEqual((c["grade"], c["first_public"]), ("B", "2026-03-01"))
        # MSC's shelter order and Maersk's suspension of Hormuz crossings. Hapag-Lloyd's suspension (T17) is left out
        # because its date rests on Arab News, grade U.
        self.assertEqual(a["confirmed_by"], ["T12", "T14"])

    def test_grade_b_rows_that_confirm_nothing_are_watch_items(self):
        watch = [w["id"] for w in DATA["watch_items"]]
        self.assertEqual(watch, [e["id"] for e in DATA["events"] if e["grade"] == "B" and e["role"] == "watch"])
        self.assertEqual(watch, ["T06", "T07", "T11", "T13", "T15", "T16", "T17"])
        self.assertIn("Arab News", next(w["reason"] for w in DATA["watch_items"] if w["id"] == "T17"))

    def test_grades_c_and_u_never_trigger(self):
        d = replay(row(1, "Lloyd's List", "https://www.lloydslist.com/x", "Missile attacks on merchant ships in the Gulf of Oman", "C"),
                   row(3, "Arab News", "https://www.arabnews.com/x", "Ships struck near Khasab", "U"), MAERSK)
        self.assertIsNone(d["alert"])
        self.assertEqual(d["watch_items"], [{"id": "T02", "reason": "grade B only, no grade A trigger"}])
        self.assertEqual({e["id"]: e["role"] for e in d["events"]}, {"T01": "info", "T02": "watch", "T03": "info"})

    def test_a_grade_a_row_that_names_no_threat_raises_no_alert(self):
        self.assertIsNone(replay(row(1, "JMIC weekly summary", UKMTO, "Weekly summary of traffic figures", "A"), MAERSK)["alert"])

    def test_a_grade_a_row_alone_raises_no_alert(self):
        self.assertIsNone(replay(row(1, "JMIC Update 001", UKMTO, "Threat CRITICAL after attacks on merchant ships", "A"))["alert"])

    def test_the_same_publisher_does_not_confirm_itself(self):
        d = replay(row(1, "JMIC Update 001", UKMTO, "Threat CRITICAL after attacks on merchant ships", "A"),
                   row(2, "JMIC Update 002", UKMTO, "JMIC: vessels told to proceed to shelter", "A"))
        self.assertIsNone(d["alert"])

    def test_a_source_quoting_the_trigger_does_not_confirm_it(self):
        quoting = row(2, "Maersk advisory", "https://www.maersk.com/x", "Citing JMIC, Maersk suspends all vessel crossings of Hormuz", "B")
        self.assertIsNone(replay(row(1, "JMIC Update 001", UKMTO, "Threat CRITICAL after attacks", "A"), quoting)["alert"])

    def test_an_independent_carrier_notice_confirms(self):
        d = replay(row(1, "JMIC Update 001", UKMTO, "Threat CRITICAL after attacks", "A"), MAERSK)
        self.assertEqual((d["alert"]["trigger"], d["alert"]["confirmed_by"]), ("T01", ["T02"]))

    def test_a_notice_dated_by_a_grade_u_report_does_not_confirm(self):
        weak = dict(MAERSK, first_public_basis="earliest dated report (Arab News, grade U)")
        d = replay(row(1, "JMIC Update 001", UKMTO, "Threat CRITICAL after attacks", "A"), weak)
        self.assertIsNone(d["alert"])
        self.assertEqual([f["type"] for f in d["flags"]], ["date-conflict"])


class LabelsAndFlagsTest(unittest.TestCase):
    def test_labels_follow_the_grade(self):
        for e in DATA["events"]:
            self.assertEqual(e["label"], {"A": "sourced", "B": "sourced", "C": "unconfirmed", "U": "lead"}[e["grade"]], e["id"])

    def test_flags_come_from_the_data(self):
        by_type = {}
        for f in DATA["flags"]:
            by_type.setdefault(f["type"], []).append(f["id"])
        self.assertEqual(by_type, {"look-ahead": ["T02"], "date-conflict": ["T17"], "weak-source": ["T18", "PS16", "AK02", "AK03"]})
        fuel = next(f["text"] for f in DATA["flags"] if f["id"] == "T02")
        self.assertIn("Fujairah VLSFO", fuel)
        self.assertIn("dated 2026-03-02", fuel)
        self.assertIn("C01", fuel)
        self.assertIn("Arab News (grade U)", next(f["text"] for f in DATA["flags"] if f["id"] == "T17"))


class ShapeTest(unittest.TestCase):
    def test_keys_in_the_order_of_interfaces_section_1(self):
        self.assertEqual(list(DATA), ["schema", "generated_at", "decision_time", "filter", "counts", "events", "alert", "watch_items", "flags"])
        self.assertEqual(DATA["schema"], "events/1")
        self.assertEqual(DATA["decision_time"], "2026-03-01T23:59:00Z")
        keys = ["id", "date", "date_precision", "first_public", "event", "threat_type", "area", "source", "publisher", "grade",
                "url", "label", "role"]
        for e in DATA["events"]:
            self.assertEqual(list(e), keys)
            self.assertIn(e["threat_type"], ["strike", "closure", "seizure", "listing", "sanctions", "interference", "other"])
            self.assertIn(e["role"], ["alert", "confirmation", "watch", "info"])
        self.assertEqual(list(DATA["alert"]), ["raised", "trigger", "confirmed_by", "text"])
        for f in DATA["flags"]:
            self.assertIn(f["type"], ["look-ahead", "weak-source", "grade-mismatch", "date-conflict", "stale"])

    def test_events_are_oldest_first(self):
        dates = [e["date"] for e in DATA["events"]]
        self.assertEqual(dates, sorted(dates))

    def test_the_committed_events_json_is_current(self):
        committed = json.loads((OUT / "events.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, build(generated_at=committed["generated_at"]),
                         "data/out/events.json is out of date: run python pipeline/replay_filter.py")


if __name__ == "__main__":
    unittest.main()
