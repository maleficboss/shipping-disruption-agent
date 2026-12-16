# Replay score: the card against what carriers did

For the worked example, the card recommends a plan costing USD 7,116,807 in total:

1. Hold position at P2, outside listed waters, for up to 48 h while Salalah confirms berth, reefer plugs and cargo acceptance (USD 302,876). Matches 3 of 8 scored rows.
2. Divert to Salalah unless a grade A source reports the strait reopened (USD 6,813,931). Matches 4 of 8 scored rows.

Both steps match actions that carriers took.

Card HMZ-FA7D2F0F, model 1.0.1 (12 Dec 2026), decision time 2026-03-01 23:59 UTC.

## How it is scored

`data/context/answer_key.csv` lists 19 carrier actions. Only the 8 marked "scoring only" are scored, and the card never sees them: they became public from 2026-03-02 to 2026-03-04, after the decision time. A step matches a row when both have the same card option.

| Option | Scored rows | Rows |
| --- | --- | --- |
| Continue | 0 | none |
| Hold | 3 | AK09, AK13, AK18 |
| Divert | 4 | AK11, AK12, AK14, AK17 |
| Reroute | 0 | none |
| Turn back | 1 | AK08 |

| Step | Card option | Matching rows | Share |
| --- | --- | --- | --- |
| 1 | Hold | AK09, AK13, AK18 | 3 of 8 |
| 2 | Divert | AK11, AK12, AK14, AK17 | 4 of 8 |

## What carriers did

| Row | Date | Who | What they did | Card option | Source (grade) |
| --- | --- | --- | --- | --- | --- |
| AK08 | 2026-02-28 | several carriers: at least 15 container ships entering or leaving the strait | reversed course | Turn back | Lloyd's List (C) |
| AK09 | 2026-03-02 | COSCO: ships in the Gulf | told to proceed to safe waters to hover or anchor | Hold | Lloyd's List (C) |
| AK11 | 2026-03-03 | MSC: all Arabian Gulf cargo in its network | declared End of Voyage: cargo discharged at the next safe port; USD 800 per container plus costs for cargo | Divert | MSC customer advisory (B) |
| AK12 | 2026-03-03 | CMA CGM: Gulf-bound vessels | diverted to contingency ports; customers pay; UAE bookings kept only for Fujairah and Khor Fakkan | Divert | CMA CGM Advisories 5 and 6 (B) |
| AK13 | 2026-03-04 | fleet (Gulf services): 16 container ships | holding outside the strait | Hold | Kpler (C) |
| AK14 | 2026-03-04 | fleet (Gulf services): 43 container ships | diverted away from Gulf ports | Divert | Kpler (C) |
| AK17 | 2026-03-04 | MSC: 18 Gulf-service ships | 15 of 18 diverted | Divert | Kpler (C) |
| AK18 | 2026-03-04 | Hapag-Lloyd: LISBON EXPRESS | holding outside the strait | Hold | Kpler (C) |

Grade B is a carrier's own advisory. Grade C is trade press or ship tracking, which is unconfirmed.

## Read this with care

- **A two-step plan gets two chances to match.** So each step is scored on its own. A plan that only held would score 3 of 8, and one that only diverted 4 of 8.
- **No scored row names Salalah.** The rows show that carriers diverted, not that they chose this port.
- **The answer key is a record of what carriers did, not proof that it was right.** A match shows that other carriers made the same kind of choice, not that it was the best one. The evidence is thin too: 6 of the 8 rows are grade C (4 from Kpler, 2 from Lloyd's List).
- **One scored row is open to question.** Under the strict "ships outside the strait" rule, AK09 would not count, leaving 7 rows (hold 2, divert 4, turn back 1), and both steps still match. That row covers COSCO ships in the Gulf.

Rebuild this page with `node eval/evaluate.mjs`.
