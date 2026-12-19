"""extractor.py: sets threat_type and area from a row's text with keyword rules. No language model.

Run from the repo root:  python pipeline/extractor.py     (prints each kept timeline row with the words that decided it)

threat_type: the first rule below whose pattern is found in the text wins, so the order matters. A JWC circular is a
listing even if it mentions attacks; an attack outranks the closures and shelter orders that follow it; electronic
interference is the threat only when nothing worse is reported. Nothing found means `other`. "Closed" counts only next to
a strait, port, terminal or canal (so "Brent closed at $72.87" is not a closure), and "shelter" only for ships (so a
government shelter order for offices is not one).

area: the place named first in the text, from the list below (sea areas, the nine ports, then countries and regions).
If two places start at the same word, the longer name wins ("Gulf of Oman" over "Gulf"). Nothing found: "not stated".
"""
from __future__ import annotations

import re
import sys

THREAT_TYPES = ("strike", "closure", "seizure", "listing", "sanctions", "interference", "other")

# (threat_type, pattern), checked in this order.
THREAT_RULES = [
    ("listing", r"\bJWLA\b|\bJWC\b|\bjoint war committee\b|\blisted areas?\b|\blisted (in full|only)\b"),
    ("seizure", r"\bseiz(e|ed|es|ing|ure)\b|\bboard(ed|ing)\b|\bhijack\w*"),
    ("sanctions", r"\bsanction\w*|\bOFAC\b"),
    ("strike", r"\battack(s|ed)?\b|\bstruck\b|\bstrikes?\b|\bmissiles?\b|\bdrones?\b|\bexplosions?\b"),
    ("closure", r"\bban(s|ned)?\b[^.;]*\btransits?\b"
                r"|\b(Hormuz|strait|ports?|terminals?|canal|waterway)\b[^.;]{0,40}\b(closed|closure)\b|\b(official )?closure\b"
                r"|\b(vessels?|ships?)\b[^.;]*\bshelter\b"
                r"|\b(suspend\w*|halt\w*|stop\w*)\b[^.;]*\b(transits?|crossings?)\b"
                r"|\b(transits?|crossings?)\b[^.;]*\b(suspended|halted|stopped)\b"),
    ("interference", r"\binterference\b|\bjamm(ing|ed)\b|\bspoof\w*|\bGNSS\b|\bGPS\b|\bAIS\b"),
]

# (area, pattern). The earliest match in the text wins.
AREA_RULES = [
    ("Strait of Hormuz", r"\b(Strait of )?Hormuz\b"),
    ("Gulf of Oman", r"\bGulf of Oman\b"),
    ("Gulf of Aden", r"\bGulf of Aden\b"),
    ("Red Sea", r"\bRed Sea\b|\bBab[- ]el[- ]Mandeb\b|\bSuez\b"),
    ("Arabian Sea", r"\b(North )?Arabian Sea\b"),
    ("Arabian Gulf", r"\b(Arabian|Persian|Upper) Gulf\b|\bthe Gulf\b(?! of)|\bGulf (region|countries|ports|states)\b"),
    ("Musandam", r"\bMusandam\b|\bKhasab\b"),
    ("Jebel Ali", r"\bJebel Ali\b"),
    ("Khor Fakkan", r"\bKhor ?Fakkan\b"),
    ("Fujairah", r"\bFujairah\b"),
    ("Sohar", r"\bSohar\b"),
    ("Duqm", r"\bDuqm\b"),
    ("Salalah", r"\bSalalah\b"),
    ("Mundra", r"\bMundra\b"),
    ("Nhava Sheva", r"\bNhava Sheva\b"),
    ("Colombo", r"\bColombo\b"),
    ("UAE", r"\bUAE\b|\bUnited Arab Emirates\b|\bDubai\b"),
    ("Oman", r"\bOman\b"),
    ("Qatar", r"\bQatar\b"),
    ("Bahrain", r"\bBahrain\b"),
    ("Kuwait", r"\bKuwait\b"),
    ("Saudi Arabia", r"\bSaudi Arabia\b"),
    ("Iraq", r"\bIraq\b"),
    ("Iran", r"\bIran\b"),
    ("Middle East", r"\bMiddle East\b"),
]

_THREATS = [(t, re.compile(p, re.I)) for t, p in THREAT_RULES]
_AREAS = [(a, re.compile(p, re.I)) for a, p in AREA_RULES]


def explain(text: str) -> dict:
    """threat_type and area, with the words in the text that decided each."""
    text = text or ""
    threat, threat_word = "other", None
    for t, pattern in _THREATS:
        m = pattern.search(text)
        if m:
            threat, threat_word = t, m.group(0)
            break
    hits = [(m.start(), -len(m.group(0)), a, m.group(0)) for a, pattern in _AREAS for m in [pattern.search(text)] if m]
    area, area_word = (min(hits)[2], min(hits)[3]) if hits else ("not stated", None)
    return {"threat_type": threat, "threat_word": threat_word, "area": area, "area_word": area_word}


def classify(text: str) -> tuple[str, str]:
    """(threat_type, area) for a row's text."""
    e = explain(text)
    return e["threat_type"], e["area"]


def main() -> int:
    from replay_filter import load_tables, passes  # only for this printout
    for row in load_tables()["timeline"]:
        if passes(row, "timeline"):
            e = explain(row["event"])
            print(f"{row['_id']}  {e['threat_type']:<12} ({e['threat_word'] or 'no keyword'!r})  {e['area']} ({e['area_word'] or 'no place'!r})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
