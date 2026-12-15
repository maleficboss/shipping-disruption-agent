# Hormuz context files (gathered 11 Dec 2026, updated 12 Dec 2026 for run 1, final check 12 Dec 2026)

Files for the capstone agent's Hormuz replay. The decision time is 23:59 UTC on 1 March 2026.

- `hormuz_event_timeline.csv`: dated events from 2023 (the war-risk listing in force) to 11 Dec 2026, each with source, grade and link.
- `route_distances.csv`: estimated sea distances in nautical miles, with days at 14 and 18 knots, and whether each route enters waters listed for war risk on 1 Mar.
- `cost_sheet.csv`: fuel, daily ship cost, war-risk premium and carrier or port charges.
- `vessel_profile.csv` (new): the scenario ship: size, draught, fuel burn at 14 and 18 knots and while holding, tank capacity, reserve policy.
- `ports.csv` (new): fixed facts for the nine ports: depth, quay, reefer plugs, dangerous-goods rules, bunkering, capacity.
- `port_status_by_date.csv` (new): what changed at each port and when: war-risk listing, JMIC threat level, port operations, bunker supply.
- `answer_key.csv` (new): one row per real carrier action, tagged with the card option it matches (continue, hold, divert, reroute, turn_back) and the port, for scoring the agent's recommendation.
- `route_distance_method.py`: the script that makes `route_distances.csv`.

- `scenario_brief.md` (new): the fictional ship, its position at the decision time, fuel on board, hull value, cargo mix and who approves. Every value is sourced or labelled assumed.

## Replay columns (new)
- `first_public`: the first day the information was public. The agent may only use rows where this is on or before 1 Mar 2026.
- `first_public_basis`: how that date was set (date printed on the source, carrier live ticker, latest event in the document, or inferred).
- `replay_use`: `input` (the agent may see it on 1 Mar), `answer_key` (what carriers actually did, for scoring only) or `context` (later facts, not for the replay).
- `date_precision` (timeline): `day` or `month`. Month-only dates are written as the first of the month.
- Cost sheet only: `value_low`/`value_high` for ranges, `per_20ft`/`per_40ft`/`per_reefer` in USD per box, `basis` (what the number is per), `paid_by` (carrier or cargo owner; "(assumed)" unless the source says so).

## Status labels
- `sourced`: read at the source named. `sourced (secondary)`: a second-hand report of a named source. `sourced (weak)`: the source names no underlying data.
- `unverified`: a figure from a source that cites nothing, or that we could not confirm at the original. Usable only if labelled.
- `assumed`: our own choice, not from any source. The team should confirm or replace it.
- `gap`: nothing found.

## Grades
A = JWC, UKMTO, JMIC. B = carrier or terminal advisories, P&I club circulars. C = trade press, price agencies, AIS analytics. U = not in the graded list (news, blogs, Wikipedia, trackers). Treat U rows as leads to confirm.

## What the agent can see on 1 March
Grade A: JWLA-032 (listed areas in force), UKMTO Advisory 003-26 and its Update 001 (28 Feb), JMIC Advisory Note 001-26 (28 Feb, threat SIGNIFICANT), JMIC Update 001 (1 Mar, threat CRITICAL). Grade B: CMA CGM Advisories 1-3, MSC shelter order and booking stop, Maersk Hormuz suspension, Hapag-Lloyd surcharge and suspension, Steamship Mutual war-risk cancellation. Prices: Fujairah VLSFO on 27 Feb, New ConTex charter rates of 26 Feb, the June 2025 war-risk precedents and the 10 Feb ship valuation behind the hull value.

Note on dates: JMIC Updates 002 and 003 print "01 March" in the header, but their content runs to 2 and 3 March, so they are dated by their latest event.

## War-risk listing on the decision date
Under JWLA-032 (in force 1 Mar), the UAE was listed in full, so Jebel Ali, Khor Fakkan and Fujairah were inside the listed area. Oman was listed only for Musandam, so Sohar, Duqm and Salalah were outside until JWLA-033 added Oman on 3 Mar. The holding area H1 (21.50N 61.00E) is outside both listed areas.

## Route distance method
Distances are great-circle legs through named waypoints (Ras al Hadd, Muscat, Masirah, Ras Madrakah, the Hallaniyat islands, Mirbat, the Hormuz traffic separation scheme, Cape Comorin, Dondra Head, Galle, Malacca, Diamond Point), summed in `route_distance_method.py`. Coastal waypoints were added on 12 Dec so that no leg crosses land (checked against a 1 km land mask); this lengthened eight legs by 3 to 21 nm. Run `python3 route_distance_method.py > route_distances.csv` to remake the file. Expect about ±5% against a routing tool. Cross-check: Colombo to Jebel Ali comes out at 1,929 nm (was 1,916 before the Cape Comorin waypoint was added), between the 1,773 nm air distance (1flt.com) and Fluent Cargo's 2,105 nm routed service with a transshipment. Check final figures in Netpas, BLM Shipping or NGA Pub. 151 before the demo.

`enters_listed_area_1mar` is `yes` when a route enters the waters listed under JWLA-032 on 1 Mar (the Gulf and the Gulf of Oman west of the line from Ras al Hadd, 22°42.5N 59°54.5E, to the Iran-Pakistan border, 25°10.5N 61°37.5E) or calls at a UAE port. The flag is conservative: JWLA-032 excludes waters within 12 nm of an unlisted coast, which it ignores. Two consequences: a ship at P1 is already inside listed waters, and Sohar is not a listed port but the approach to it from P2 or H1 crosses listed waters, so price the transit.

Positions are examples: P1 = Gulf of Oman approach, 24.50N 58.50E. P2 = Arabian Sea on the India/Colombo track, 20.00N 62.00E. H1 = holding area off Ras al Hadd, 21.50N 61.00E (new, for the hold option).

## Conflicts found
- Hapag-Lloyd's Hormuz suspension: the notice prints no date; its live ticker lists it on 3 Mar; Arab News reported it on 1 Mar.
- Maersk's Hormuz suspension was published on 1 Mar, not 2 Mar as the earlier notes said.
- JWLA-033 did not add Djibouti (earlier notes said it did).
- When the mid-year truce ended: Wikipedia says 6-12 Jul; UKMTO says the US-Iran MOU expired 17 Aug.
- Hormuz transits 3-5 Dec: S&P counts 0 cargo transits; US NCAGS reports about 33 assisted per day; UKMTO corroborates 178 in the week to 4 Dec.
- Singapore VLSFO now: 822.50 USD/mt (OilPriceAPI, 10 Dec) vs 670 (Dan-Bunkering, 1 Dec).

## Gaps
No actual war-risk quote existed on 1 Mar (cover was being cancelled; the range is assumed), war-risk rate for calls at the alternate ports, port tariffs at the alternate ports, VLSFO prices at Salalah, Sohar and Khor Fakkan (bunkering is available there; ports.csv), a primary source for fuel burn and tank capacity (burn has a secondary cross-check in vessel_profile.csv), specs for Mundra, Nhava Sheva and Colombo, Sohar's status on 1 Mar, and the Khor Fakkan to Jebel Ali road distance.

## Team decisions (12 Dec 2026)
1. War-risk rate on 1 Mar: range 0.2% to 0.7% of hull value per 7 days, labelled assumed (cost_sheet.csv). The card shows low and high cost per option. Updated 12 Dec from 0.25% to 2.5%: the 2.5% figure was first quoted on 11 Mar, so it broke the replay rule. The new range rests on the last precedent public before 1 Mar, the June 2025 Iran-Israel war (S&P Global, 19 Jun 2025): Persian Gulf 0.2%, Israeli ports 0.7%. 2.5% stays in the cost sheet as a labelled stress case (context only).
2. Ship size: 6,500 TEU, so the daily ship cost uses the New ConTex rate of 26 Feb. Fuel burn is scaled from the 8,293 TEU model ship by (6500/8293)^(2/3) = 0.85 and labelled assumed. Length (293 m), beam (40 m) and deadweight (72,982 t) come from Hapag-Lloyd's page for Le Havre Express (6,350 TEU). Draught is not published there; the 12-15 m class range from MAN stands, and the scenario uses 14.0 m.
3. Fujairah VLSFO of 27 Feb (USD 515/t) is treated as public on 27 Feb and used as an input.
4. The 7 carrier actions visible on 1 Mar are inputs the agent sees (labelled unconfirmed if grade C or U) and are not scored. Of the 12 later actions, 8 are scored (divert 4, hold 3, turn back 1) and 4 are kept but not scored: AK10 is a booking stop, AK15 ships moved to other services, AK16 ships trapped inside the Gulf, and AK19 the November pattern (answer_key.csv, column `use`).
5. Scenario draught stays 14.0 m, so the card must rule out Fujairah for discharge (13 m arrival limit) and point to Khor Fakkan (16 m). Fujairah stays open for refuelling, because bunkers there are delivered at anchorage.

## Changes in the final check (12 Dec 2026)
- `scenario_brief.md` written: MV Scenario Express (fictional), 6,500 TEU, at P2 at 23:59 UTC on 1 Mar, 600 t of fuel on board, hull value USD 50m, 3,240 boxes (200 reefers, 40 dangerous-goods boxes including 4 of class 1.4S), no US, UK or Israeli links.
- Route legs that crossed land (Oman coast near Muscat, Masirah Island, the Dhofar coast; Sumatra and Sri Lanka on the Singapore reference leg) now go through coastal waypoints. Eight legs grew by 3 to 21 nm; P1 to Duqm by 5.6%.
- New column `enters_listed_area_1mar` in `route_distances.csv`.
- War-risk range re-anchored to sources public before 1 Mar (team decision 1); three June 2025 reference rows and a stress-case row added to `cost_sheet.csv`. Hull value filled.
- `answer_key.csv`: AK10, AK15, AK16 and AK19 marked not scored; AK08 dated 28 Feb, matching the timeline.
- `ports.csv`: bunkering filled for Fujairah (at anchorage, so the 13 m berth draught does not bar refuelling), Khor Fakkan, Sohar and Salalah, with sources.
- `vessel_profile.csv`: fuel on board and hull value filled, reserve rounded up to 137 t, and a fuel-burn cross-check from Notteboom and Carriou (82 t/day at 18 kn against the 85 used; 39 at 14 kn against 45.5).
- `hormuz_event_timeline.csv`: four `first_public` values that were cut off mid-word (such as "2026-05 (n") are now full dates.
