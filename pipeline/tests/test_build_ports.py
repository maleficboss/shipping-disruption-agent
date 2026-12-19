"""ports.json holds the nine ports with what was known about each at the decision time, and agrees with the model."""
import json
import re
import unittest

from build_ports import NO_STATUS, TOO_OLD, age_hours, build
from common import DECISION_DATE, OUT, ROOT, read_rows

DATA = build(generated_at="2026-12-19T00:00:00Z")
PORTS = {p["name"]: p for p in DATA["ports"]}
LISTED = {"Jebel Ali", "Khor Fakkan", "Fujairah"}


class PortsTest(unittest.TestCase):
    def test_nine_ports_named_exactly_as_in_ports_csv(self):
        self.assertEqual([p["name"] for p in DATA["ports"]], [r["port"] for r in read_rows("ports")])
        self.assertEqual(list(PORTS), ["Jebel Ali", "Khor Fakkan", "Fujairah", "Sohar", "Duqm", "Salalah", "Mundra", "Nhava Sheva", "Colombo"])

    def test_listed_on_the_decision_date_follows_jwla_032(self):
        # UAE listed in full; Oman only for Musandam until JWLA-033 on 3 Mar (look-ahead); India and Sri Lanka not listed.
        self.assertEqual({n: p["listed_on_decision_date"] for n, p in PORTS.items()}, {n: n in LISTED for n in PORTS})

    def test_listed_agrees_with_the_model(self):
        model = (ROOT / "model/card_model.js").read_text(encoding="utf-8")
        listed = {name: flag == "true" for name, flag in re.findall(r'^  "([^"]+)":\s*\{ country: "[^"]+",\s*listed: (true|false)', model, re.M)}
        self.assertEqual(len(listed), 10)  # the model also has Jeddah, which is not in ports.csv
        for name, p in PORTS.items():
            self.assertEqual(p["listed_on_decision_date"], listed[name], name)

    def test_no_status_from_after_the_decision_time(self):
        for p in DATA["ports"]:
            self.assertLessEqual(p["status"]["first_public"], DECISION_DATE, p["name"])
        for name in ("Sohar", "Duqm", "Salalah"):  # JWLA-033 of 3 Mar would say "listed (Oman added)"
            self.assertEqual(PORTS[name]["status"]["source"], "JWC JWLA-032")

    def test_jebel_ali_has_the_arab_news_report_as_a_lead(self):
        p = PORTS["Jebel Ali"]
        self.assertEqual((p["status"]["date"], p["status"]["grade"], p["status_age_hours"], p["stale"]), ("2026-03-01", "U", 23.98, False))
        self.assertTrue(any("grade U" in f for f in p["flags"]))

    def test_a_status_older_than_24_hours_is_stale(self):
        p = PORTS["Salalah"]
        self.assertGreater(p["status_age_hours"], 24)
        self.assertTrue(p["stale"])
        self.assertIn(TOO_OLD, p["flags"])
        self.assertEqual(age_hours("2026-02-28"), 47.98)

    def test_a_port_with_no_kept_status_is_stale_with_its_flag(self):
        ports = [r for r in read_rows("ports") if r["port"] == "Sohar"]
        only_later = [r for r in read_rows("port_status") if r["port"] == "Sohar" and r["first_public"] != "2023-12-18"]
        self.assertTrue(only_later)  # JWLA-033 of 3 Mar and the 1 Mar gap row, neither of which passes the filter
        p = build(ports, only_later, generated_at="x")["ports"][0]
        self.assertEqual((p["status"], p["status_age_hours"], p["stale"]), (None, None, True))
        self.assertIn(NO_STATUS, p["flags"])
        self.assertEqual(NO_STATUS, "no status found by the decision time")

    def test_facts_are_the_csv_columns_as_strings_without_empty_ones_or_notes(self):
        csv_rows = {r["port"]: r for r in read_rows("ports")}
        for name, p in PORTS.items():
            for k, v in p["facts"].items():
                self.assertEqual(v, csv_rows[name][k])
                self.assertTrue(v.strip(), f"{name}.{k} is empty")
            self.assertNotIn("note", p["facts"])  # some notes describe events after the decision time
        self.assertEqual(PORTS["Khor Fakkan"]["facts"]["max_draft_m"], "16.0")


class ShapeTest(unittest.TestCase):
    def test_keys_in_the_order_of_interfaces_section_2(self):
        self.assertEqual(list(DATA), ["schema", "generated_at", "decision_time", "stale_after_hours", "ports"])
        self.assertEqual((DATA["schema"], DATA["decision_time"], DATA["stale_after_hours"]), ("ports/1", "2026-03-01T23:59:00Z", 24))
        for p in DATA["ports"]:
            self.assertEqual(list(p), ["name", "country", "listed_on_decision_date", "facts", "status", "status_age_hours", "stale", "flags"])
            self.assertEqual(list(p["status"]), ["text", "date", "first_public", "type", "source", "grade", "url"])

    def test_the_committed_ports_json_is_current(self):
        committed = json.loads((OUT / "ports.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, build(generated_at=committed["generated_at"]),
                         "data/out/ports.json is out of date: run python pipeline/build_ports.py")


if __name__ == "__main__":
    unittest.main()
