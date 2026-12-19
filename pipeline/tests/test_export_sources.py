"""sources.json shows the registry, and only grade A may raise an alert; run_all writes the three files in order."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import build_ports
import replay_filter
import run_all
from common import OUT
from export_sources import build
from grader import publishers

DATA = build(generated_at="2026-12-19T00:00:00Z")


class SourcesTest(unittest.TestCase):
    def test_only_grade_a_can_alert(self):
        for p in DATA["publishers"]:
            self.assertEqual(p["can_alert"], p["grade"] == "A", p["publisher"])
        self.assertEqual([p["publisher"] for p in DATA["publishers"] if p["can_alert"]],
                         ["Joint War Committee", "UKMTO", "JMIC", "IMO", "Canal authorities"])

    def test_every_registry_publisher_once_grade_a_first(self):
        self.assertEqual(sorted(p["publisher"] for p in DATA["publishers"]), sorted(p["publisher"] for p in publishers()))
        grades = [p["grade"] for p in DATA["publishers"]]
        self.assertEqual(grades, sorted(grades, key="ABCU".index))

    def test_domains_are_the_publishers_own_sites_not_hosts(self):
        jwc = next(p for p in DATA["publishers"] if p["publisher"] == "Joint War Committee")
        self.assertEqual(jwc["domains"], ["lmalloyds.com"])
        self.assertIn("hksoa.org", jwc["note"])
        vhss = next(p for p in DATA["publishers"] if p["publisher"] == "VHSS")
        self.assertEqual(vhss["domains"], [])
        self.assertIn("hellenicshippingnews.com", vhss["note"])

    def test_keys_in_the_order_of_interfaces_section_3(self):
        self.assertEqual(list(DATA), ["schema", "generated_at", "publishers"])
        self.assertEqual(DATA["schema"], "sources/1")
        for p in DATA["publishers"]:
            self.assertEqual(list(p), ["publisher", "grade", "domains", "can_alert", "note"])

    def test_the_committed_sources_json_is_current(self):
        committed = json.loads((OUT / "sources.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, build(generated_at=committed["generated_at"]),
                         "data/out/sources.json is out of date: run python pipeline/run_all.py")


class RunAllTest(unittest.TestCase):
    def test_writes_the_three_files_in_order_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                self.assertEqual(run_all.main(Path(tmp)), 0)
            text = printed.getvalue()
            names = ["events.json", "ports.json", "sources.json"]
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), names)
            positions = [text.index(f"{n}:") for n in names]
            self.assertEqual(positions, sorted(positions))
            self.assertIn("16 of 65 timeline rows", text)
            files = {n: json.loads((Path(tmp) / n).read_text(encoding="utf-8")) for n in names}
            self.assertEqual(files["events.json"], replay_filter.build(generated_at=files["events.json"]["generated_at"]))
            self.assertEqual(files["ports.json"], build_ports.build(generated_at=files["ports.json"]["generated_at"]))
            self.assertEqual(files["sources.json"], build(generated_at=files["sources.json"]["generated_at"]))


if __name__ == "__main__":
    unittest.main()
