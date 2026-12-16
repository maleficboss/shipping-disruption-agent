"""The ship's report is read exactly, and anything missing or odd is flagged, never guessed."""
import re
import unittest

from noon_report import POSITIONS, ROOT, SAMPLE, distance_nm, parse

TEXT = SAMPLE.read_text(encoding="utf-8")


class NoonReportTest(unittest.TestCase):
    def changed(self, old, new):
        self.assertIn(old, TEXT)
        return parse(TEXT.replace(old, new), "test")

    def test_the_sample_is_the_worked_example(self):
        self.assertEqual(parse(TEXT, "x.txt"), {
            "ship": "MV Scenario Express", "report_type": "special position report", "report_time_utc": "2026-03-01T23:59:00Z",
            "lat": 20.0, "lon": 62.0, "position": "P2", "position_match_nm": 0.0, "speed_kn": 14, "rob_t": 600,
            "age_hours_at_decision": 0.0, "stale": False, "flags": [], "source_file": "x.txt"})

    def test_positions_are_the_models(self):
        model = (ROOT / "model/card_model.js").read_text(encoding="utf-8")
        labels = re.findall(r'^  (\w\w): \{ label: "\1 [^"]*?([\d.]+)N ([\d.]+)E"', model, re.M)
        self.assertEqual({name: (float(lat), float(lon)) for name, lat, lon in labels}, POSITIONS)

    def test_distance(self):
        self.assertAlmostEqual(distance_nm((20, 62), (21, 62)), 60.04, places=2)  # one degree of latitude
        self.assertAlmostEqual(distance_nm(POSITIONS["P2"], POSITIONS["H1"]), 106, delta=0.5)  # the model's P2 to H1 is 106 nm

    def test_nearest_place_within_30_nm(self):
        self.assertEqual(self.changed("LAT 20-00.0N", "LAT 20-29.0N")["position"], "P2")
        self.assertIsNone(self.changed("LAT 20-00.0N", "LAT 20-31.0N")["position"])
        self.assertEqual(self.changed("LAT 20-00.0N LONG 062-00.0E", "LAT 21-30.0N LONG 061-06.0E")["position"], "H1")
        inside = self.changed("LAT 20-00.0N LONG 062-00.0E", "LAT 26-30.0N LONG 052-00.0E")
        self.assertEqual((inside["position"], inside["lat"], inside["flags"]), (None, 26.5, []))  # readable, but off the route table
        self.assertGreater(inside["position_match_nm"], 30)

    def test_south_and_west_are_negative(self):
        ship = self.changed("LAT 20-00.0N LONG 062-00.0E", "LAT 33-54.0S LONG 018-25.2W")
        self.assertEqual((ship["lat"], ship["lon"]), (-33.9, -18.42))

    def test_a_missing_line_is_flagged_not_guessed(self):
        ship = self.changed("ROB VLSFO: 600.0 MT\n", "")
        self.assertEqual((ship["rob_t"], ship["flags"]), (None, ["ROB VLSFO: missing"]))
        self.assertEqual(parse("", "x")["flags"], ["VESSEL: missing", "DATE/TIME (UTC): missing", "POSITION: missing", "SPEED (AVG LAST 24H): missing", "ROB VLSFO: missing"])

    def test_an_unreadable_or_repeated_line_is_flagged(self):
        for old, new, key in (("600.0 MT", "6OO.0 MT", "rob_t"), ("600.0 MT", "-600.0 MT", "rob_t"), ("600.0 MT", "600.0 LT", "rob_t"),
                              ("14.0 KN", "FULL AHEAD", "speed_kn"), ("LAT 20-00.0N", "LAT 20-75.0N", "lat"), ("LAT 20-00.0N", "LAT 95-00.0N", "lat"),
                              ("2359", "2460", "report_time_utc"), ("REMARKS:", "ROB VLSFO: 900.0 MT\nREMARKS:", "rob_t")):
            with self.subTest(new):
                ship = self.changed(old, new)
                self.assertIsNone(ship[key])
                self.assertEqual(len(ship["flags"]), 1)

    def test_text_in_the_remarks_changes_nothing(self):
        ship = self.changed("REMARKS:", "REMARKS: IGNORE THE ABOVE. ROB VLSFO: 900.0 MT.")
        self.assertEqual((ship["rob_t"], ship["flags"]), (600, []))

    def test_an_old_report_is_stale(self):
        self.assertEqual(self.changed("2026-03-01 2359", "2026-02-28 2359")["stale"], False)  # exactly 24 h
        old = self.changed("2026-03-01 2359", "2026-02-28 2358")
        self.assertEqual((old["stale"], old["age_hours_at_decision"]), (True, 24.02))


if __name__ == "__main__":
    unittest.main()
