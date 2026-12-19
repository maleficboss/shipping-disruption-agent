"""The keyword rules set threat_type and area the way a person reading the text would."""
import unittest

from extractor import THREAT_TYPES, classify, explain
from replay_filter import build


class ThreatTypeTest(unittest.TestCase):
    def test_the_four_cases_in_the_plan(self):
        self.assertEqual(classify("threat raised to CRITICAL after attacks on merchant ships")[0], "strike")
        self.assertEqual(classify("bans transit")[0], "closure")
        self.assertEqual(classify("JWLA")[0], "listing")
        self.assertEqual(classify("AIS and electronic interference")[0], "interference")

    def test_seizure_sanctions_and_other(self):
        self.assertEqual(classify("IRGC boarding and seizure of a container ship")[0], "seizure")
        self.assertEqual(classify("OFAC sanctions on a shipping network")[0], "sanctions")
        self.assertEqual(classify("Emergency Conflict Surcharge from 2 Mar")[0], "other")

    def test_the_order_of_the_rules(self):
        self.assertEqual(classify("JWLA-033 lists Oman after attacks")[0], "listing")
        self.assertEqual(classify("missile attacks; carriers suspend Hormuz transits")[0], "strike")
        self.assertEqual(classify("vessels told to shelter; expect AIS interference")[0], "closure")

    def test_words_that_only_look_like_a_threat(self):
        self.assertEqual(classify("ICE Brent closed at $72.87/bbl; Fujairah VLSFO $515/mt")[0], "other")
        self.assertEqual(classify("offices close under government shelter guidance")[0], "other")
        self.assertEqual(classify("Le Havre Express (IMO 9332872)")[0], "other")
        self.assertEqual(classify("the Strait of Hormuz is closed")[0], "closure")

    def test_explain_shows_the_deciding_words(self):
        e = explain("Maersk suspends all vessel crossings of the Strait of Hormuz")
        self.assertEqual((e["threat_type"], e["threat_word"]), ("closure", "suspends all vessel crossings"))
        self.assertEqual((e["area"], e["area_word"]), ("Strait of Hormuz", "Strait of Hormuz"))


class AreaTest(unittest.TestCase):
    def test_the_first_place_named_wins(self):
        self.assertEqual(classify("attacks in the Gulf of Oman, Musandam approaches and UAE coastal waters")[1], "Gulf of Oman")
        self.assertEqual(classify("activity in the Arabian Gulf, Gulf of Oman and Strait of Hormuz")[1], "Arabian Gulf")

    def test_the_gulf_of_oman_is_not_the_gulf(self):
        self.assertEqual(classify("ships in the Gulf of Oman")[1], "Gulf of Oman")
        self.assertEqual(classify("all vessels inside the Gulf")[1], "Arabian Gulf")

    def test_ports_and_no_place(self):
        self.assertEqual(classify("DP World halts all Jebel Ali terminals")[1], "Jebel Ali")
        self.assertEqual(classify("Emergency Conflict Surcharge from 2 Mar")[1], "not stated")


class EventsTest(unittest.TestCase):
    def test_every_kept_event_has_a_type_and_the_trigger_is_a_strike_in_the_gulf_of_oman(self):
        data = build(generated_at="x")
        for e in data["events"]:
            self.assertIn(e["threat_type"], THREAT_TYPES, e["id"])
            self.assertTrue(e["area"], e["id"])
        t10 = next(e for e in data["events"] if e["id"] == "T10")
        self.assertEqual((t10["threat_type"], t10["area"]), ("strike", "Gulf of Oman"))


if __name__ == "__main__":
    unittest.main()
