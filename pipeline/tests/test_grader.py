"""The grader gives each source its publisher's grade, and the registry covers every source in the data."""
import re
import unittest

from common import DECISION_TIME, FILES, ROOT, read_rows
from grader import GRADES, domains_in, explain, grade, graded_rows, load_registry, mismatches, publishers

UKMTO_PDF = "https://www.ukmto.org/-/media/ukmto/products/20260228-ukmto_advisory_003-26.pdf"


class GraderTest(unittest.TestCase):
    def test_ukmto_and_jmic_are_grade_a(self):
        self.assertEqual(grade("UKMTO Advisory 003-26", UKMTO_PDF), ("UKMTO", "A"))
        self.assertEqual(grade("JMIC Update 001 to Advisory Note 001-26", UKMTO_PDF), ("JMIC", "A"))

    def test_carriers_are_grade_b(self):
        self.assertEqual(grade("Maersk advisory", "https://www.maersk.com/news/articles/2026/03/01/x"), ("Maersk", "B"))
        self.assertEqual(grade("MSC customer advisory", "https://www.msc.com/en/newsroom/x"), ("MSC", "B"))
        self.assertEqual(grade("CMA CGM Middle East situation updates", "https://www.cma-cgm.com/news/5344/x"), ("CMA CGM", "B"))
        self.assertEqual(grade("Hapag-Lloyd live ticker", "https://www.hapag-lloyd.com/en/x.html"), ("Hapag-Lloyd", "B"))

    def test_an_unknown_site_is_grade_u(self):
        self.assertEqual(grade("Gulf Shipping Blog", "https://gulf-shipping-blog.example/post")[1], "U")
        self.assertEqual(grade("", "https://gulf-shipping-blog.example/post"), ("gulf-shipping-blog.example", "U"))
        self.assertEqual(grade("", ""), ("unknown", "U"))

    def test_the_url_decides_when_the_text_names_no_publisher(self):
        self.assertEqual(grade("advisory", UKMTO_PDF), ("UKMTO", "A"))

    def test_a_hosted_copy_keeps_the_publishers_grade_and_notes_the_host(self):
        e = explain("Joint War Committee JWLA-032 (copy hosted by the Hong Kong Shipowners Association)",
                    "https://hksoa.org/wp-content/uploads/2023/12/JWLA032_dated_18.12.2023.pdf")
        self.assertEqual((e["publisher"], e["grade"], e["host"]), ("Joint War Committee", "A", "hksoa.org"))
        e = explain("Lloyd's List via Boston Report", "https://thebostonreport.com/x")
        self.assertEqual((e["publisher"], e["grade"], e["host"]), ("Lloyd's List", "C", "thebostonreport.com"))

    def test_a_cited_source_is_not_the_publisher(self):
        self.assertEqual(grade("Wikipedia citing UKMTO", "https://en.wikipedia.org/wiki/x"), ("Wikipedia", "U"))
        self.assertEqual(grade("Hapag-Lloyd news; date from Arab News", "https://www.hapag-lloyd.com/x"), ("Hapag-Lloyd", "B"))
        self.assertEqual(grade("Gulf Shipping Blog citing JMIC", "https://gulf-shipping-blog.example/x")[1], "U")

    def test_a_grade_a_name_on_an_unlisted_site_is_only_a_lead(self):
        self.assertEqual(grade("UKMTO Advisory 003-26", "https://ukmto-alerts.example.net/003-26.pdf"), ("UKMTO", "U"))

    def test_an_imo_number_is_not_the_imo(self):
        self.assertEqual(grade("Hapag-Lloyd fleet page, Le Havre Express (IMO 9332872)", "https://www.hapag-lloyd.com/x")[0], "Hapag-Lloyd")
        self.assertEqual(grade("Vessel register (IMO 9332872)", "")[1], "U")

    def test_every_row_in_the_csvs_grades_without_error(self):
        rows = graded_rows()
        self.assertEqual(len(rows), sum(len(read_rows(k)) for k in FILES))
        for r in rows:
            self.assertIn(r["grade"], GRADES, r["id"])
            self.assertTrue(r["publisher"], r["id"])

    def test_the_registry_is_built_from_the_data(self):
        # Every row that names a source and carries a grade finds its publisher in the registry,
        # and every domain linked from the CSVs is a publisher's own site or a known host.
        for r in graded_rows():
            if r["source"].strip() and r["csv_grade"]:
                self.assertNotEqual(r["found_by"], "none", f"{r['file']} {r['id']}: {r['source']!r} is not in the registry")
        known = {d for p in publishers() for d in p["domains"]} | {h["domain"] for p in publishers() for h in p["hosts"]}
        for key in FILES:
            for row in read_rows(key):
                for d in domains_in(row.get("source_url", "")):
                    self.assertTrue(any(d == k or d.endswith("." + k) for k in known), f"{row['_id']}: {d} not in the registry")

    def test_registry_shape(self):
        reg = load_registry()
        names = [p["publisher"] for p in reg["publishers"]]
        self.assertEqual(len(names), len(set(names)))
        for p in reg["publishers"]:
            self.assertIn(p["grade"], GRADES)
            for d in p["domains"] + [h["domain"] for h in p["hosts"]]:
                self.assertRegex(d, r"^(?!www\.)[a-z0-9.-]+\.[a-z]+$")
        self.assertEqual({p["publisher"] for p in reg["publishers"] if p["grade"] == "A" and p["in_data"]},
                         {"Joint War Committee", "UKMTO", "JMIC"})

    def test_mismatches_are_reported(self):
        # Forwarder pages (Kuehne+Nagel) and a Financial Times figure are U under the grade rules but C in the CSVs.
        # None of these rows is a replay input. If this list changes, look at the CSV or the registry, not this test.
        found = {(r["file"], r["id"], r["csv_grade"], r["grade"]) for r in mismatches()}
        timeline = "hormuz_event_timeline.csv"
        self.assertEqual(found, {(timeline, t, "C", "U") for t in ("T08", "T19", "T28", "T30", "T31")}
                         | {("cost_sheet.csv", "C24", "C", "U")})

    def test_decision_time_matches_the_model(self):
        model = (ROOT / "model/card_model.js").read_text(encoding="utf-8")
        self.assertEqual(re.search(r'export const DECISION_TIME = "([^"]+)"', model).group(1), DECISION_TIME)


if __name__ == "__main__":
    unittest.main()
