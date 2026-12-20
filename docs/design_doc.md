# AI agent for ocean shipping disruption: research and design

2026-12-12 · @justkiki

## Overview

This doc designs an AI agent that builds a decision card for a container line's operations centre and the ship's master when a security event hits a ship's route, and tests it on a replay of the Hormuz closure at 23:59 UTC on 1 March 2026. For the scenario ship it recommends holding at P2 for up to 48 hours while Salalah confirms, then diverting to Salalah, for USD 7,116,807 across ship and cargo; both steps match actions carriers took by 8 March. Every number comes from one formula module that the interactive demo runs unchanged, and nothing is sent without a named person's approval.

**Interactive demo:****[Hormuz decision card](https://claude.ai/artifact/4q3cwSoqcGBgUNm3Dxikmg)****.** It opens on the worked example, checks on load that its card_model.js matches the hash in Part D and that it reproduces the golden file exactly, and lets you change any input, switch on edge cases and approve or reject the drafted messages.

| Part | What it answers |
|---|---|
| A | How container shipping works, who decides, and where it breaks |
| B | How the agent detects, builds options, checks fuel, costs, recommends and notifies, with every formula |
| C | What Windward, StormGeo and Wärtsilä, project44, flight dispatch and TradeLens teach us |
| D | Components, data, flow, card layout, approvals, threat model, edge cases, evaluation, worked example, roadmap and open risks |
| Sources, work log | Every source with grade and date; what we read, decided, could not verify and were unsure about |

**Replay rules.** The decision time is 23:59 UTC on 1 March 2026. The agent uses only rows whose first_public date is on or before 1 March and whose replay_use is "input"; answer-key and context rows stay hidden. Only grade A sources (IMO and SOLAS, JWC, UKMTO and JMIC, canal authorities) can trigger an alert. Anything published later is labelled look-ahead wherever it appears.

**Labels.** Every number carries a source and date or the word "assumed". "Inferred" marks a judgement we drew ourselves; "unconfirmed" marks a claim resting on grade C.

**Files** (in the project folder agent_mvp/):

| File | What it is | Run |
|---|---|---|
| card_model.js | The fuel, cost, gate and ranking model (version 1.0.1) | Imported by everything below |
| golden_summary.js, worked_example.mjs | Build the worked example's summary; write the golden file | node worked_example.mjs |
| worked_example_expected.json | The golden output the demo must match |  |
| test_card_model.mjs | Golden test plus safety properties | node test_card_model.mjs |
| replay_filter.py | Applies the replay cutoff and flags look-ahead | python3 -I replay_filter.py |
| route_extension.py | Jeddah and relay distances, land-mask checked | python3 route_extension.py |
| demo.html | The demo page (published as the artifact above) | Serve the folder and open it |

## Part A: How ocean container shipping works

A container moves through eight hand-offs between booking and delivery, and at each one a different party holds the decision, the data and the risk. The economics that matter for a disruption are simple: one ship carries thousands of boxes, costs about USD 151,000 a day to keep waiting in this scenario, and has no quick substitute, while contracts (bills of lading, Incoterms, End of Voyage clauses and general average) push most of the cost of a broken voyage onto cargo owners. The flaws that hurt most are single points of failure (IT, chokepoints, insurance cover) and missing or late data, and those are what the agent must be built around.

### A1. From booking to delivery

| Stage | What happens | Who decides | Documents and data |
|---|---|---|---|
| 1. Booking | Shipper or forwarder asks for space on a sailing; carrier confirms | Shipper or forwarder books; carrier accepts | Booking request and confirmation (EDIFACT IFTMBF/IFTMBC, DCSA Booking API) |
| 2. Empty release and packing | Carrier releases an empty box; shipper packs it; dangerous goods (DG) are declared | Shipper packs; carrier accepts DG | Release order, DG declaration (DCSA Dangerous Goods Declaration standard) |
| 3. Weighing and gate-in | Shipper sends the verified gross mass (VGM); the box enters the terminal | Shipper (VGM); terminal (gate) | VGM is mandatory under SOLAS VI/2 since 1 July 2016 and is a condition for loading ([IMO](https://imo.org/en/OurWork/Safety/Pages/Verification-of-the-gross-mass.aspx)); EDIFACT VERMAS, CODECO |
| 4. Load planning and loading | Carrier's planners and the terminal build the stowage plan; master accepts it | Carrier plans; master has final say on stability and safety | Bay plan (BAPLIE), load list (DCSA Load List and Bay Plan standard) |
| 5. Bill of lading and export clearance | Carrier issues the bill of lading (B/L); customs clears the export | Carrier issues; customs clears | B/L or electronic B/L (DCSA Bill of Lading standard), customs cargo report (CUSCAR) |
| 6. Ocean voyage | Ship sails its rotation, often via a transshipment hub | Carrier's operations centre sets the voyage; master navigates and keeps safety authority (SOLAS V/34-1) | Vessel schedules (DCSA Operational Vessel Schedules), status events (DCSA Track & Trace, IFTSTA), noon reports |
| 7. Arrival, discharge, import clearance | Agent files arrival data; terminal discharges; customs clears | Port authority (berth and entry); terminal; customs | Maritime Single Window pre-arrival data, mandatory at ports worldwide since 1 January 2024 ([IMO](https://imo.org/en/MediaCentre/PressBriefings/Pages/Mandatory-Maritime-Single-Window-One-year-to-go-.aspx)); DCSA Port Call and Arrival Notice standards |
| 8. Delivery and empty return | Consignee collects the box; the empty goes back | Consignee and haulier; carrier sets free time | Delivery order, gate-out; demurrage (box at terminal) and detention (box outside) start after free time |

Insurers sit beside every stage: hull and machinery and war-risk underwriters cover the ship, the P&I club covers the owner's liabilities, and cargo insurers cover the goods. DCSA lists eleven standards today, from Booking to Track & Trace and Port Call ([DCSA documentation](https://dcsa.org/documentation), read 12 Dec 2026). Most carriers still exchange data by EDIFACT, so the agent must read both.

### A2. The principles underneath

**Hub-and-spoke networks and alliances.** Big ships run between hubs and smaller shuttles feed the spokes. The Gemini Cooperation of Maersk and Hapag-Lloyd started on 1 February 2025 with 57 services, about 340 ships, 29 mainliners and 28 shuttles (4 of them in the Middle East) and a reliability target above 90% ([Hapag-Lloyd, 31 Jan 2025](https://www.hapag-lloyd.com/en/company/press/releases/2025/01/gemin-cooperation-launches-operations.html), grade B). A hub network makes a diversion more costly than it looks: the boxes on one ship were planned to connect with other ships.

**The speed-fuel trade-off.** Fuel burn rises roughly with the cube of speed. The scenario ship burns 45.5 t a day at 14 knots and 85.0 t at 18 knots (vessel_profile.csv, assumed), which is 0.135 t against 0.197 t per nautical mile. At USD 515 per tonne, going 4 knots faster costs about USD 32 more fuel per mile but saves 0.00066 days per mile, worth about USD 97 per mile once ship hire and cargo carrying cost are counted. Slow steaming saves money in normal times; once cargo is late, speed can pay for itself. The card therefore lets the reader compare 14 and 18 knots.

**The bill of lading.** The B/L is a receipt, evidence of the contract of carriage and a document of title. Its war and liberty clauses let the carrier deviate and, if the voyage cannot be completed safely, discharge at another port and treat the voyage as ended there.

**Incoterms risk transfer.** Under the ICC's Incoterms 2020, risk passes to the buyer when goods are loaded on board for FOB, CFR and CIF sales, but only at delivery for DAP and DDP. For Gulf importers buying FOB or CIF, the cost of a disrupted voyage falls on the consignee unless the seller's terms say otherwise.

**End of Voyage (EoV).** When a carrier declares EoV, its duty ends at the port where it lands the cargo; onward transport, storage and handling are for the cargo's account. MSC did this for all Arabian Gulf cargo on 3 March 2026, with a USD 800 per container deviation surcharge ([MSC advisory](https://www.msc.com/en/newsroom/customer-advisories/2026/march/important-notice-end-of-voyage-declaration-for-shipments-to-the-arabian-gulf), grade B; after the replay's decision date, so context only).

**General average (GA).** When a sacrifice or expense is made to save the whole venture, ship and cargo share it in proportion to their values. After Ever Given blocked the Suez Canal for about six days in March 2021, the owner declared GA and goods were released only once receivers paid or pledged their share ([S&P Global, 25 Jun 2021](https://www.spglobal.com/commodityinsights/en/market-insights/latest-news/shipping/062521-shipping-agreement-reached-to-release-ever-given-but-cargo-deliveries-hinge-on-claims-division), grade C, unconfirmed). GA is not the default in a war-risk diversion, but it applies if the ship is struck and expenses are incurred for common safety.

**War-risk listed areas and premiums.** The Joint War Committee lists areas where hull war cover needs notice and an additional premium (AP), usually a share of hull value per 7 days. On the decision date, circular JWLA-032 (18 Dec 2023, grade A) listed the UAE, the Gulf and the Gulf of Oman west of Ras al Hadd, but Oman only for Musandam. P&I war cover can be cancelled at short notice: Steamship Mutual cancelled Gulf cover 72 hours after 00:00 GMT on 1 March 2026 ([circular L.478](https://www.steamshipmutual.com/l478-war-risks-notice-cancellation), grade B). The last Gulf precedent before the decision date was 0.2% of hull value, with 0.7% for Israeli ports, in June 2025 (S&P Global, 19 Jun 2025, grade C). Ships with US, UK or Israeli links paid 25 to 50% more in the Red Sea in early 2024 ([Reuters, 8 Feb 2024](https://www.insurancejournal.com/news/international/2024/02/08/759917.htm), grade U lead).

### A3. How ocean shipping differs from air, rail and road

Ocean is the cheapest mode per tonne-km by a wide margin. For the scenario ship, hire plus fuel is USD 66,572 + 45.5 × 515 = USD 90,005 a day. At 14 knots it covers 622 km a day with about 48,400 t of cargo (4,840 TEU at 10 t per TEU, assumed), so the ship costs about 0.30 US cents per tonne-km before port and box costs. A 40 ft box trucked at the card's assumed USD 1.50 per km carrying about 20 t (assumed) costs 7.5 cents per tonne-km, 25 times more. Air costs more again per tonne-km; we did not find a graded, dated figure for air or rail, so the doc does not quote one.

Lead times run the other way. Colombo to Jebel Ali alone is 1,929 nm, 5.7 days at 14 knots (route_distances.csv); a flight takes hours and a truck reroutes within the hour. Risk sits differently too. A delayed flight or truck affects one load, and the operator usually re-plans the next day. A ship holds thousands of boxes for many owners, and the contracts above leave most of the cost of a broken voyage with them.

That is why rerouting a ship is so costly. In the worked example one ship carries 3,240 boxes worth about USD 194 million (assumed). Each day it waits costs about USD 151,000: USD 66,572 hire, USD 5,305 of fuel while holding and USD 79,562 of inventory carrying cost. There is no next ship within hours. Moving the same boxes over land from Salalah to Jebel Ali costs about USD 6.1 million in trucking alone (Part B5).

### A4. Operational flaws

Severity uses the Part A scale: Critical (loss of life, ship or cargo, or a system-wide outage), High (multi-day disruption with no fallback), Medium (recurring cost, delay or missing data that blocks the agent), Low (friction or paper steps).

| # | Flaw | What breaks | Who is hurt | Evidence (grade, date) | Severity |
|---|---|---|---|---|---|
| F1 | One IT estate runs bookings, terminals and ship plans | Every system at once; staff fall back to paper | Carrier, terminals, every customer | NotPetya hit Maersk in the last week of Q2 2017; impact USD 200 to 300 million across Maersk Line, APM Terminals and Damco ([Maersk Q2 2017 report, 16 Aug 2017](https://investor.maersk.com/news-releases/news-release-details/interim-report-q2-2017), B) | Critical |
| F2 | Terminal IT is a single point of failure | Land-side gates and yard stop | Hauliers, importers | DP World Australia cut its network from the internet on 10 Nov 2023, restarted on 13 Nov and cleared a 30,137-container backlog by 20 Nov ([DP World](https://www.dpworld.com/australia/news/releases/media-statement-update-on-cybersecurity-incident/), B) | High |
| F3 | A chokepoint blocks with no route around it | Every ship in the queue waits or takes a far longer route | Carriers, all cargo on board | Ever Given blocked Suez for about six days in March 2021, then was held from 13 April over a claim ([S&P Global, 25 Jun 2021](https://www.spglobal.com/commodityinsights/en/market-insights/latest-news/shipping/062521-shipping-agreement-reached-to-release-ever-given-but-cargo-deliveries-hinge-on-claims-division), C, unconfirmed) | High |
| F4 | Armed attacks close a route for months | Services reroute via the Cape; capacity and rates swing | Carriers, shippers, transit states | Galaxy Leader hijacked off Hodeidah on 19 Nov 2023 ([US MARAD MSCI 2023-005A, a national maritime security alert not in the team's grade list, treated as ](https://www.maritime.dot.gov/msci/2023-005a-red-sea-hijacking)[A](https://www.maritime.dot.gov/msci/2023-005a-red-sea-hijacking)); Suez transits down 42% and container ship transits down 67% ([UNCTAD, 22 Feb 2024](https://unctad.org/press-material/disruptions-key-global-shipping-route-suez-canal-panama-canal-and-black-sea-signal), B) | High |
| F5 | Seizure of a ship and crew | Ship, crew and cargo held | Crew, owner, cargo owners | MSC Aries seized by Iranian authorities in the Strait of Hormuz on 13 Apr 2024 with 25 crew ([MSC, 16 Apr 2024](https://www.msc.com/en/newsroom/customer-advisories/2024/april/msc-aries-incident-update), B) | Critical |
| F6 | War cover withdrawn at 72 hours' notice | A ship inside the area trades uninsured or must buy cover back | Owner, charterer, crew | Steamship Mutual L.478, 1 Mar 2026 (B) | High |
| F7 | GNSS and AIS interference | Own position and other ships' positions become unreliable | Crew, ship, anyone relying on AIS | JMIC 008-25 Update 006 (17 Jun 2025, A): persistent GNSS interference from near Bandar Abbas and in Hormuz; UKMTO 003-26 (28 Feb 2026, A) warns of AIS and electronic interference | High (Critical if it causes a collision or grounding, inferred) |
| F8 | Port specs and status are not published in machine-readable form | Agent cannot confirm draught, reefer plugs, DG rules or opening | Ops centre, reefer and DG shippers | Reefer plugs at Khor Fakkan, Sohar and Duqm, Salalah's DG rules and all alternate-port tariffs are gaps (project README, 12 Dec 2026) | Medium |
| F9 | No shared real-time data layer across carriers, ports and shippers | Each party sees a different picture; messages are re-keyed | Everyone; the agent most | Maersk and IBM shut TradeLens because "full global industry collaboration has not been achieved" ([Maersk, 29 Nov 2022](https://www.maersk.com/news/articles/2022/11/29/maersk-and-ibm-to-discontinue-tradelens), B) | Medium |
| F10 | Cost shifts to cargo with little notice (EoV, GA, surcharges) | Cargo owners face onward costs, bonds and liens | Cargo owners, uninsured shippers most | MSC EoV with USD 800 per box, 3 Mar 2026 (B); Ever Given cargo released only against GA security (S&P Global, C, unconfirmed) | Medium (High for uninsured cargo, inferred) |
| F11 | Wrong or missing cargo data (weights, DG classes, reefer lists) | Stowage, port acceptance and fuel checks run on bad inputs | Crew, terminals | SOLAS VI/2 VGM rule (IMO, A) exists because declared weights were unreliable (inferred) | Medium |
| F12 | Split authority between shore and master is not written into the workflow | Orders and the master's own safety calls cross | Master, ops centre | SOLAS V/34-1: no owner or charterer may prevent the master taking a decision needed for safety of life at sea (A); gap in tooling inferred | Low |
| F13 | Notices travel by email and PDF | Delay and re-keying errors | Ops staff | UKMTO and JMIC publish PDFs; carriers publish web notices (observed 12 Dec 2026, inferred as a flaw) | Low |

## Part B: How the agent fits into a disruption

The agent runs nine stages from a grade A advisory to approved messages and has the decision card ready within 30 minutes; only a grade A source raises an alert, and only once a second, independent source agrees. In the Hormuz replay it recommends holding at P2 for up to 48 hours while Salalah confirms, then diverting to Salalah, for USD 7.12 million across ship and cargo against USD 9.47 million for holding 60 days, and every cheaper option is blocked by listed waters or unconfirmed reefer plugs. Every figure below comes from card_model.js, the one formula module that the demo also runs, and nothing leaves the agent until a named person approves it.

### B1. Stages

| # | Stage | Minutes after the grade A advisory | What the agent does | Person in the loop |
|---|---|---|---|---|
| 1 | Detect | 0 to 5 | Reads UKMTO, JMIC, JWC and canal authority feeds; tags threat type, area and time | None; nothing is sent |
| 2 | Confirm | 5 to 10 | Looks for a second, independent grade A or B source | Duty ops manager sees unconfirmed watch items |
| 3 | Find exposed ships | 10 to 12 | Matches fleet positions (noon reports, fleet tracker, AIS) against the area; pulls fuel on board and a cargo summary | Last noon report from the chief engineer is the fuel input |
| 4 | Build options | 12 to 18 | Five options with named ports and routes; port checks | None |
| 5 | Check fuel | 18 to 20 | Need, reserve and margin per option; refuel stop if short | Chief engineer confirms fuel on board and burn |
| 6 | Cost | 20 to 24 | Cost lines, carrier and cargo split, ±20% sensitivity | None |
| 7 | Recommend | 24 to 27 | Gates first, then lowest total cost; two-step plan; break-even | CSO signs off any High-risk option; master keeps safety authority |
| 8 | Draft messages | 27 to 30 | Drafts to the master, ports, cargo owners and insurers | Duty ops manager approves; head of network ops after 2 h |
| 9 | Monitor | Continuous | Watches advisories, ship position and port replies; a material change issues a fresh card | Same approvers |

The minutes for each stage are a design target (assumed). Stages 1 to 3 run once per advisory and stages 4 to 8 once per exposed ship. The clock starts at the publication time printed on the advisory, not when the agent first reads it, so a slow feed shows up as a late card instead of hiding.

### B2. Detect

Only grade A sources raise an alert. A grade B source on its own makes a watch item, grade C appears only labelled "unconfirmed", and grade U is a lead for a person to check. An alert needs a second source from a different publisher that is not simply quoting the first.

| Threat type | Grade A trigger | Second source | Replay evidence (published on or before 1 Mar 2026) |
|---|---|---|---|
| Strikes on ships | UKMTO or JMIC advisory | Another A, or a carrier or P&I notice (B) | JMIC Update 001 (A, 1 Mar): threat CRITICAL after attacks in the Gulf of Oman, the Musandam approaches and UAE waters |
| Closure or transit ban | JMIC or UKMTO; canal authority notice for canals | Carrier suspension notices (B) | JMIC Advisory Note 001-26 (A, 28 Feb): Iran reportedly bans transit by VHF hails, no official closure; Maersk and Hapag-Lloyd suspend transits (B, 1 Mar) |
| Boarding and seizure | UKMTO incident report | Flag state or P&I circular (B) | None among replay inputs; precedent MSC Aries, 13 Apr 2024 (Part A, F5) |
| War-risk listing change | JWC circular | P&I or broker circular (B) | JWLA-032 in force (A, 18 Dec 2023); Steamship Mutual L.478 cancels Gulf war cover 72 h after 00:00 GMT on 1 Mar (B) |
| Sanctions | Government lists (US OFAC, UK, EU) | Flag or P&I circular (B) | None in the replay |

In the replay the alert is JMIC Update 001, confirmed by L.478 and four carrier notices, all dated 1 March. UKMTO Advisory 003-26 (A, 28 Feb) adds the warning of AIS and electronic interference that sets the fuel check's position buffer.

Two points for the team. Sanctions lists are official but are not in the project's grade list; this doc treats them as grade A for sanctions alerts only, and the team should confirm that. The replay filter (replay_filter.py) keeps 16 of the 65 timeline rows as inputs and found no look-ahead that breaks the rules, but it flags three things to watch: the Fujairah fuel price of 27 Feb, whose only readable copy is dated 2 Mar; the Hapag-Lloyd suspension date, which rests on a grade U report; and four grade U input rows that the agent may use only as leads.

### B3. Options and port checks

| Option | Named candidates | Sea leg from P2 | Onward leg |
|---|---|---|---|
| Continue | Jebel Ali | 627 nm through the strait | None |
| Hold | In place at P2; a ship inside listed waters moves to H1 off Ras al Hadd first | 0 nm now, 627 nm once the strait reopens | None |
| Divert | Khor Fakkan, Fujairah, Sohar, Duqm, Salalah | 452, 445, 415, 242, 499 nm | Truck to Jebel Ali: 182, 177, 224, 854, 1,177 km |
| Reroute | Jeddah, as a Red Sea landbridge | 1,839 nm via the Gulf of Aden and Bab el-Mandeb | Truck 2,166 km across Saudi Arabia |
| Turn back | Mundra, Nhava Sheva, Colombo | 461, 622, 1,311 nm | Store until the strait reopens, then relay 967, 1,189, 1,929 nm |

No sea route into the Gulf avoids Hormuz, so for Gulf cargo "reroute" means landing it on another coast and trucking it in. Sea distances come from route_distances.csv; Jeddah and the Mundra relay come from route_extension.py, which uses the same great-circle method and checks every leg against a 1 km land mask. Road distance is great-circle km × 1.3 (assumed). Two checks support the factor: Salalah to Dubai is 1,226 km by road (Bayut, grade U) against 1,177 km modelled to Jebel Ali, and Sohar to Jebel Ali is 214 km (Rome2Rio, grade U) against 224 km modelled.

Each port is checked against this ship and its cargo. A blocking failure stops a recommendation; anything else becomes a task to confirm before approval. Dangerous goods never block, because a refused DG box can stay on board (assumed).

| Port | Listed (JWLA-032) | Draught 14.0 m | 200 reefer plugs | 40 DG boxes | Bunkers | Status on 1 Mar | Blocks on |
|---|---|---|---|---|---|---|---|
| Khor Fakkan | Listed | Pass (16.0 m) | Unconfirmed | 4 class 1.4S boxes need a UAE permit | Barge from Fujairah | No report; JMIC reports UAE port congestion | Reefer |
| Fujairah | Listed | Fail (13.0 m arrival limit) | Unconfirmed | Unconfirmed | At anchorage | No report | Draught, reefer |
| Sohar | Port not listed; route is | Pass (18 m) | Unconfirmed | Unconfirmed | At anchorage | No status found (gap) | Reefer |
| Duqm | Not listed | Pass (18 m) | Unconfirmed | Unconfirmed | Offered | No report | Reefer |
| Salalah | Not listed | Pass (16 to 18 m) | Pass (more than 1,500 plugs) | Unconfirmed | By barge | No report | Nothing |
| Jeddah | Listed | Not published | Unconfirmed | Unconfirmed | Unconfirmed | Saudi Red Sea coast listed | Reefer |
| Mundra, Nhava Sheva, Colombo | Not listed | Not checked (gap) | Unconfirmed | Unconfirmed | Unconfirmed | No report | Reefer |

Risk tiers are fixed rules. Critical means the route transits Hormuz while a grade A source reports a ban and a CRITICAL threat, or the ship has US, UK or Israeli links and enters listed Gulf waters (the seizure precedent). High means the route enters JWC-listed waters. Medium means outside listed areas but inside the UKMTO advisory area, and Low means the Indian and Sri Lankan ports. An option can be recommended only if it is not Critical, a High option has CSO sign-off, the fuel check passes or a refuel stop exists, and no port check blocks.

### B4. Fuel

```text
sail_days     = nm / (speed_kn × 24)
fuel_need_t   = (nm + position_error_nm) / (speed_kn × 24) × burn(speed) + hold_days × burn_hold
margin_t      = fuel_on_board_t − fuel_need_t − reserve_t        pass if margin_t ≥ 0
if short      : refuel at the nearer of Duqm or Salalah (bunkers, outside listed waters); add the round trip
max_hold_days = (fuel_on_board_t − reserve_t − sailing fuel) / burn_hold
```

| Input | Value | Source |
|---|---|---|
| Fuel on board | 600 t | scenario_brief.md, assumed |
| Reserve | 137 t (3 days at 45.5 t, rounded up) | vessel_profile.csv, assumed |
| Burn at 14 kn / 18 kn / holding | 45.5 / 85.0 / 10.3 t a day | vessel_profile.csv, scaled to 6,500 TEU by 0.85 (team decision 2), assumed |
| Position error buffer | 20 nm | Assumed; sized for the interference warned of in UKMTO 003-26 (A, 28 Feb 2026) |
| Speed | 14 kn service speed | scenario_brief.md |

| Option | Fuel need (t) | Margin after reserve (t) | Result |
|---|---|---|---|
| Continue | 670.9 | −207.9 | Fails: 84.9 t to Jebel Ali, then 583.3 t at anchor while trapped 56.6 days; no refuel inside the Gulf can be counted on |
| Hold 60 days | 705.6 | −242.6 | Reserve reached after 36.4 days; refuel at Duqm, 484 nm round trip, 65.5 t |
| Khor Fakkan / Fujairah / Sohar | 63.9 / 63.0 / 58.9 | 399.1 / 400.0 / 404.1 | Pass |
| Duqm / Salalah | 35.5 / 70.3 | 427.5 / 392.7 | Pass |
| Jeddah | 251.7 | 211.3 | Pass |
| Mundra / Nhava Sheva / Colombo | 65.1 / 86.9 / 180.2 | 397.9 / 376.1 / 282.8 | Pass |

The recommended plan adds 48 hours of holding (20.6 t) before the Salalah leg, so its need is 90.9 t and its margin 372.1 t. Duqm and Salalah are the only bunker ports outside listed waters on 1 March; Fujairah, the region's main bunker hub, is inside them, and Khor Fakkan relies on barges from it. We found no fuel price for Salalah, Sohar or Khor Fakkan, so every option uses Fujairah VLSFO at USD 515 a tonne (OPIS, 27 Feb 2026, grade C). The hold option's fuel line counts the 1.4 days of the Duqm detour at both sailing and holding burn, about 15 t or USD 7,600 too much, which leaves hold slightly conservative.

The plan is costed at 14 knots. At 18 knots the Salalah leg takes 1.16 days instead of 1.49 and needs 102.1 t instead of 70.3 t (both with the buffer), and the plan comes out USD 32,465 cheaper (USD 7,084,342) because ship hire and cargo waiting fall faster than fuel cost rises. The card shows both speeds; the master decides.

### B5. Cost

```text
extra_ship_days = option sail days + hold days − plan sail days      (plan: 627 nm at 14 kn = 1.87 days, 84.9 t)
ship_time       = extra_ship_days × hire_per_day
fuel            = (option sail fuel + hold fuel + refuel detour fuel − 84.9 t) × fuel_price
war_risk        = blocks × rate × hull_value × (1.5 if US, UK or Israeli links, else 1)
                  blocks = 7-day periods in listed waters: 1 per entry; continue = ceil(max(closure, sail + port days) / 7)
road_km         = great-circle km × road_circuity
truck_per_box   = rate_per_km × road_km + fixed_per_box + border_fee     (reefer: 40 ft rate × reefer factor)
trucking        = n20 × c20 + n40 × c40 + n_reefer × c_reefer
N               = boxes / clearance_per_day                              (days to clear the port)
storage         = TEU × max(0, N − free_days)² / (2N) × storage_per_TEU_day
reefer_power    = n_reefer × N/2 × power_per_day
cargo_delay     = extra_ship_days + N/2 + road_km / truck_km_per_day + 0.5 × border crossings
inventory       = cargo_delay × cargo_value × carrying_rate / 365
turn back adds  : handling = boxes × 2 × per_move; storage = TEU × max(0, wait − free_days) × rate;
                  reefer_power = n_reefer × wait × power_per_day; relay = TEU × relay_per_TEU
total           = carrier lines + cargo lines + war_risk
surcharge       = 1,640 × 2,000 + 1,400 × 3,000 + 200 × 4,000 = USD 8,280,000 (transfer, kept out of total)
```

The storage formula assumes boxes leave evenly over N days, so the average box waits N/2 days and pays only for days past free time. The surcharge moves money from cargo to carrier without creating cost, so the card shows it beside the total instead of inside it.

| Input | Value | Status and source |
|---|---|---|
| Ship hire | USD 66,572 a day | Sourced: VHSS New ConTex, 6,500 TEU, 26 Feb 2026 (C) |
| Fuel price | USD 515 a tonne | Sourced: OPIS Fujairah VLSFO, 27 Feb 2026 (C) |
| Hull value | USD 50 million | Assumed, from a 10 Feb 2026 valuation (C) |
| War-risk rate | 0.2% to 0.7% of hull per 7 days | Assumed, team decision 1; 2.5% is a stress case only |
| Link multiplier | 1.5 | Assumed, from Reuters, 8 Feb 2024 (U lead: 25 to 50% more) |
| Cargo value | USD 193.6 million (USD 40,000 a TEU, USD 80,000 a reefer) | scenario_brief.md, assumed |
| Carrying cost | 15% a year, USD 79,562 a day | scenario_brief.md, assumed |
| Surcharge | USD 2,000 / 3,000 / 4,000 per 20 ft / 40 ft / reefer | CMA CGM Advisory 2, 28 Feb 2026 (B), used as a stand-in (assumed) |
| Trucking | USD 1.20 a km per 20 ft, 1.50 per 40 ft, reefer × 1.3, USD 150 fixed per box | Assumed |
| Border fees | USD 100 per box Oman to UAE, 200 Saudi Arabia to UAE | Assumed |
| Road speed, port clearance | 500 km a day; 300 boxes a day | Assumed |
| Port storage, reefer power | 5 free days, then USD 15 per TEU a day; USD 50 per reefer a day | Assumed |
| Turn back | USD 5 per TEU a day storage, USD 120 per crane move, USD 400 per TEU relay | Assumed |
| Closure length | 60 days | Assumed planning horizon; the card shows the break-even instead of relying on it |

| Option | Extra ship days | Cargo delay (days) | Risk | Carrier (USD m) | Cargo (USD m) | Total (USD m) | Can be recommended |
|---|---|---|---|---|---|---|---|
| Continue | +56.63 (trapped) | 0 if Jebel Ali works | Critical | 4.97 to 7.22 | 0.00 | 4.97 to 7.22 | No: Critical, fuel |
| Hold 60 days at P2 | +60.00 | 60.00 | Medium | 4.45 to 4.70 | 4.77 | 9.22 to 9.47 | Yes |
| Divert Khor Fakkan | −0.52 | 5.24 | High | 0.05 to 0.30 | 1.88 | 1.93 to 2.18 | No: High, reefer |
| Divert Fujairah | −0.54 | 5.21 | High | 0.05 to 0.30 | 1.86 | 1.91 to 2.16 | No: High, draught, reefer |
| Divert Sohar | −0.63 | 5.72 | High | 0.04 to 0.29 | 2.43 | 2.47 to 2.72 | No: High, reefer |
| Divert Duqm | −1.15 | 6.46 | Medium | −0.10 | 5.30 | 5.20 | No: reefer |
| **Divert Salalah** | −0.38 | 7.87 | Medium | −0.03 | 6.85 | **6.81** | **Yes** |
| Reroute via Jeddah | +3.61 | 14.34 | High | 0.42 to 0.67 | 12.10 | 12.52 to 12.77 | No: High, reefer |
| Turn back Mundra | −0.49 | 61.01 | Low | −0.04 | 9.45 | 9.41 | No: reefer |
| Turn back Nhava Sheva | −0.01 | 61.67 | Low | 0.00 | 9.49 | 9.49 | No: reefer |
| Turn back Colombo | +2.04 | 63.88 | Low | 0.18 | 9.59 | 9.78 | No: reefer |

Ranges run from the low to the high war-risk rate; ranking uses the high rate. Hold and the turn-back ports also exceed the 21 days the reefer cargo is assumed to tolerate, which the card flags.

**Who pays.** Under End of Voyage, onward trucking, storage, reefer power, handling and relay move to cargo. The Salalah option splits like this:

| Line | Working | USD | Payer with EoV | Payer without EoV |
|---|---|---|---|---|
| Ship time | −0.38 days × 66,572 | −25,361 | Carrier | Carrier |
| Fuel | (67.6 − 84.9) t × 515 | −8,927 | Carrier | Carrier |
| Trucking | 1,640 × 1,661.80 + 1,400 × 2,014.75 + 200 × 2,544.18 | 6,054,837 | Cargo | Carrier |
| Storage | 4,840 × (10.8 − 5)² ÷ 21.6 × 15 | 113,068 | Cargo | Carrier |
| Reefer power | 200 × 5.4 × 50 | 54,000 | Cargo | Carrier |
| Inventory | 7.87 days × 79,562 | 626,313 | Cargo | Cargo |
| War risk | Not in listed waters | 0 | None | None |
| **Total** |  | **6,813,931** | Carrier −34,287, cargo 6,848,218 | Carrier 6,187,618, cargo 626,313 |

This is the incentive problem the card has to show. With EoV and the surcharge, diverting leaves the carrier about USD 8.3 million better off than its plan, while holding costs it USD 4.45 to 4.70 million; cargo owners carry the whole cost of the diversion. The card therefore ranks options by total cost to ship and cargo together, never by the carrier's line, and shows both.

**General average.** No option's total includes GA, because a choice of route does not declare it; a casualty does. If the ship is struck and the owner declares GA, cargo's share is cargo value ÷ (cargo value + ship value + freight at risk). With USD 193.6 million of cargo and a USD 50 million hull, that is up to 79.5% (freight at risk is unknown, so this is an upper bound). Cargo is released only against GA security (Ever Given, Part A), so the card warns on every option that enters listed waters.

**Demurrage, detention and penalties.** Demurrage at the alternate port is the storage line: one combined rate after free time (assumed). Detention is not a separate line in version 1: the boxes go to the same consignees as planned, and the extra road time (2.9 days at most, for Salalah) is assumed to fall inside normal free time; otherwise detention = boxes × days past free time × daily rate, and we have no sourced rate. The scenario has no contract penalties (scenario_brief.md); where they exist, penalty = rate × max(0, delay − grace days) per contract. Inventory carrying cost is in every option.

**Sensitivity.** Each input below moved by ±20%, ranked by the largest change in any recommendable option's total:

| Input | Largest change | −20% | +20% | Pick changes? |
|---|---|---|---|---|
| Closure length (60 days) | USD 1.82 m | Hold 7.65 m, Salalah 6.81 m | Hold 11.29 m, Salalah 6.81 m | No |
| Trucking rates | USD 1.15 m | Salalah 5.67 m | Salalah 7.96 m | No |
| Road circuity (1.3) | USD 1.09 m | Salalah 5.73 m | Salalah 7.90 m | No |

Cargo value (USD 0.95 million) and ship hire (USD 0.80 million) come next. Fuel price and war-risk rate move totals by less than USD 0.1 million. The pick stays Salalah in every run.

### B6. Recommend

> **Step 1:** Hold position at P2, outside listed waters, for up to 48 h while Salalah confirms berth, reefer plugs and cargo acceptance (USD 302,876). **Step 2:** Divert to Salalah unless a grade A source reports the strait reopened (USD 6,813,931). **Plan total USD 7,116,807.**

**Why:** Salalah is the cheapest option that stays outside listed waters, has plugs for all 200 reefers and keeps 392.7 t above the fuel reserve; holding 48 hours first costs USD 0.3 million and keeps the cheaper choices open if Duqm confirms or the strait reopens.

Holding costs USD 151,438 a day (hire 66,572 + 10.3 t × 515 + carrying 79,562), so the divert is cheaper only if the strait stays shut longer than 6,813,931 ÷ 151,438 = 45 days. The card shows that break-even next to the pick so ops can judge it against the latest advisory.

Cheaper options are blocked, and the card says what would unblock them: Duqm saves USD 1.62 million if its agent confirms 200 reefer plugs; Khor Fakkan, Fujairah and Sohar save USD 4.09 to 4.66 million but need CSO and master sign-off for listed waters plus reefer confirmation, and Fujairah fails on draught regardless.

**Not confirmed at decision time:** Salalah's acceptance of 40 DG boxes and its operating status and yard space (no port report on 1 March); the war-risk quote for 1 March (rate assumed); trucking rates and Omani road capacity for 3,240 boxes (assumed); closure length (assumed); Jebel Ali's status (grade U lead only).

### B7. Notify

The agent drafts; people send. Internal escalation alerts to named approvers go without approval because they only ask a person to look. Everything to the ship, ports, cargo owners and insurers waits for approval.

| Message | To | Channel and format | Approver | Backup |
|---|---|---|---|---|
| Voyage instruction: hold at P2 up to 48 h, then Salalah | Master | Email over VSAT; Inmarsat-C if VSAT is down (scenario_brief.md) | Duty ops manager; CSO co-signs security content | Head of network ops after 2 h |
| Berth, reefer and DG request; pre-arrival data | Salalah port and agent | DCSA Port Call message where the port takes it, else email; pre-arrival data through the national Maritime Single Window via the agent | Duty ops manager | Head of network ops |
| Call cancellation | Jebel Ali terminal and agent | DCSA Port Call or email | Duty ops manager | Head of network ops |
| EoV and option notice | Cargo owners and forwarders | Email and customer portal; DCSA Track & Trace event where subscribed | Duty ops manager plus commercial or legal sign-off for EoV (role assumed) | Head of network ops |
| Route change notice | War-risk underwriters and P&I club, via broker | Email | CSO | Duty ops manager |
| Position and route report | UKMTO | Master's own report; the agent only drafts it | Master | None: the master sends |

The decision deadline is 6 hours after the card: 05:59 UTC on 2 March, with the backup approver from 01:59 UTC. If nobody approves by then, nothing is sent, the ship keeps its current safe position outside listed waters under the master's authority, and the card escalates to the CSO. Every action is written to an append-only approval log: card ID, model version and input hash, message ID and draft hash, approver name and role, decision (approve, edit or reject) and the edit made, time in UTC, channel, send result and acknowledgement.

## Part C: Lessons from existing tools

Five existing tools and practices already solve parts of this problem: Windward explains its risk alerts, StormGeo and Wärtsilä put the shore's recommendation on the master's own screen, project44 runs an exceptions agent that leaves the decision to an analyst, airline dispatch shares authority between dispatcher and captain by rule, and TradeLens shows what happens when a tool needs the whole industry to join. We borrow the explanation, the human decision, the shared ship-shore plan, the two-key release and the use of standards that already exist. We do not borrow anything that needs paid data feeds, industry-wide participation or licences the shipping industry does not have.

| Tool | What it does (source, date) | Price and plan | What we borrow | What does not transfer, and why |
|---|---|---|---|---|
| Windward | "Contextualizes every alert using behavioral history, ownership structures, voyage patterns" and lets customers set their own risk indicators ([Risk and compliance page](https://windward.ai/solutions/risk-and-compliance/), read 12 Dec 2026, vendor). Separates a lost AIS signal from a ship going dark ([Mind the AIS gap](https://windward.ai/blog/mind-the-ais-gap/), 20 Nov 2019, vendor) | Not published; demo on request. We do not use it | A reason on every alert; flag and ownership risk as an input; treat an AIS gap as "unknown", not as "dark" | Its main job is screening other ships. Our agent decides for our own ship, whose position comes from noon reports and the fleet tracker. Satellite data is not free |
| StormGeo BVS and Wärtsilä Voyage Optimiser | BVS: "Optimize your route for least cost, required arrival time or least time"; "Masters can receive and import our recommended track directly into BVS" ([StormGeo BVS routing](https://www.stormgeo.com/bvs-routing/), undated, vendor). Wärtsilä: "connects between the vessel and onshore management", plans around "no-go areas and ECAs, ECO speed" and will "monitor the progress of the voyage against the plan" ([Wärtsilä Voyage Optimiser](https://www.wartsila.com/marine/products/fleet-optimisation/voyage-and-ports/voyage-optimiser-tool), read 12 Dec 2026, vendor) | Not published. Wärtsilä's is an optional add-on to a Fleet Optimisation Solution subscription. We use neither | Listed areas as hard no-go constraints; a choice of objective shown to the user; one plan that ship and shore both see; progress tracked against plan, which triggers a fresh card | Weather routing over long ocean legs is not our decision. Ours is a choice among five discrete options under war risk, decided in hours |
| project44 AI Ocean Exceptions Agent | Monitors shipments, detects roll risk, contacts carriers, retrieves options, documents the root cause and presents it for review; "Analysts retain full authority over rebooking decisions"; thresholds set by the customer; claims under 5 minutes and up to 35 hours earlier warning ([project44 press release](https://www.project44.com/press-releases/project44-launches-ai-ocean-exceptions-agent-to-autonomously-resolve-rolled-container-disruptions), 2 Mar 2026, vendor) | Not published. We do not use it | The agent proposes and a named person decides; thresholds the ops centre sets; a written root cause for every card; a hard time target | It works for a shipper rebooking boxes, not for a ship's operator. Its speed claims are the vendor's own and unverified. It was published after the replay's decision date, so it is a design lesson only |
| Airline flight dispatch | The dispatcher and the captain are "jointly responsible for preflight planning, delay, and dispatch release"; the dispatcher can cancel or redispatch; the captain has full authority in flight ([14 CFR 121.533](https://www.law.cornell.edu/cfr/text/14/121.533), US federal rule, official) | Not a product | Two-key release: ops centre approves, the master accepts or overrides; a numbered release document (our approved card); redispatch (a fresh card when the situation changes) | Dispatchers are licensed and the rule is mandatory; ship ops centres have no such licence or rule. Aviation plans alternates before departure by rule; ships do not, so we keep a standing alternate-port list per route instead |
| TradeLens (Maersk and IBM) | Shipping data platform closed because "the need for full global industry collaboration has not been achieved"; offline by the end of Q1 2023 ([Maersk, 29 Nov 2022](https://www.maersk.com/news/articles/2022/11/29/maersk-and-ibm-to-discontinue-tradelens), grade B) | Closed | Build on what one carrier already has: its own fleet data, DCSA standards, EDIFACT and email | A shared industry ledger. Our agent must work for one company on day one |

**Windward: explain every alert.** The best lesson from Windward is not its data but that every alert arrives with its context. Our card does the same: each option lists the rule that blocked it, the source and grade behind the event, and the inputs behind every number. Windward's split between a lost signal and a ship that has gone dark matters here because GNSS and AIS interference is reported around Hormuz (JMIC, A, 17 Jun 2025). The agent treats a missing or jumping position as unknown, widens the fuel buffer and asks the master, instead of guessing. Windward's use of ownership structures also shows that flag and ownership links change risk, which is why the card's Critical tier depends on US, UK or Israeli links.

**StormGeo and Wärtsilä: one plan on both screens.** These tools close the gap between a shore recommendation and the bridge: the master imports the suggested track and the shore watches progress against it. We copy the shape without the product. The approved card becomes a voyage instruction the master acknowledges, and the monitor stage compares the ship's reported position and fuel with the plan. A deviation, a new advisory or a port reply issues a fresh card. No-go areas as hard inputs map directly to JWC listed areas, which our risk gate already treats as High.

**project44: the agent works, the analyst decides.** project44's design is the closest to ours: detect, gather options, explain, and hand to a person who keeps "full authority". We borrow that line nearly word for word, plus the idea that the customer sets the thresholds. In our case the ops centre sets the closure horizon, review window and risk tolerance in the inputs panel. What does not transfer is the position: project44 sits with the shipper and has to ask carriers for data, while our agent sits with the carrier and holds the ship's data directly.

**Flight dispatch: two keys and a release.** Aviation has written down the split authority that shipping leaves implicit (Part A, F12). A dispatch release needs both dispatcher and captain, and either can stop the flight. Our approval points follow that pattern: the ops centre approves the card and the messages, and the master accepts the voyage instruction or overrides it under SOLAS V/34-1, with both recorded in the log. A redispatch in flight is our fresh card mid-diversion. We could not read EASA's conflict zone bulletin page (the fetch failed), so we do not draw on it.

**TradeLens: do not wait for the industry.** TradeLens failed for lack of participation, not technology. The agent therefore needs nobody new to join. It reads public advisories, the carrier's own fleet data and port replies by email, and it writes in formats ports and customers already accept: DCSA Port Call and Track & Trace where they are live, and email everywhere else.

## Part D: The design

The design is a small system around one formula module: a watcher reads grade A and B sources, card_model.js builds the decision card, and an approval service holds every outbound message until a named person approves it. It runs on free tiers with no paid data, uses message templates instead of a language model by default, and keeps working through an IT outage because the card is a single file that runs without a network. Three people can build the MVP in eight days, and the worked example and replay score at the end are what the demo must reproduce exactly.

### D1. Components

| # | Component | Job | Built with | Cost |
|---|---|---|---|---|
| 1 | Source watcher | Polls allowlisted pages (UKMTO and JMIC products, JWC circulars, carrier and P&I notices); stores each file with its URL, fetch time, publication time and SHA-256 hash | Python, httpx, pypdf | Free. Runs on a laptop or a scheduled GitHub Actions job (free for public repositories) |
| 2 | Source registry and grader | Maps each publisher to grade A, B, C or U; only A can raise an alert | JSON file | Free |
| 3 | Event extractor | Pulls threat type, area, time and status from the text | Rules and keyword patterns, checked by a person | Free. Optional model: Claude Haiku 5.5 at USD 0.10 per million input tokens and USD 0.50 per million output tokens, no free tier, so it is off by default |
| 4 | Fleet state | Position, speed, fuel on board, cargo summary, flag and ownership links | Noon report parser, fleet tracker CSV, manual entry | Free |
| 5 | Port registry | Specs and dated status for each candidate port | CSV plus entries from port agents' replies | Free |
| 6 | Card model | Options, port checks, fuel, cost, gates, two-step plan, break-even, sensitivity, replay score | card_model.js, one ES module with no dependencies, run by Node and the browser | Free |
| 7 | Card page | Shows the card, the inputs and the drafts; works offline; prints | One static HTML file | Free: GitHub Pages for a public repository, or a Claude artifact page as for this demo |
| 8 | Drafting | Fills message templates with the card's numbers | JS templates | Free |
| 9 | Approval service and log | Approve, edit or reject each draft; append-only log chained by hashes | Python with SQLite | Free |
| 10 | Outbound gateway | Sends only approved messages; in the MVP it writes to an outbox file and sends nothing | Python | Free |
| 11 | Monitor | Re-runs the card when an input changes and supersedes the old card | Python scheduler | Free |

### D2. Data sources and what already exists

The agent reuses what carriers, DCSA and the authorities already publish, and adds only the decision card on top.

| Data | Source | Grade | How the agent reads it | Cost | Fallback |
|---|---|---|---|---|---|
| Security advisories | UKMTO and JMIC products on ukmto.org | A | PDF poll | Free | Duty desk reads the site |
| Listed areas | JWC circulars (Lloyd's Market Association) | A | PDF poll | Free | Broker or P&I circular (B) |
| Canal notices | Canal authorities | A | Web page | Free | Carrier advisories |
| Carrier and P&I notices | Maersk, MSC, CMA CGM, Hapag-Lloyd; P&I clubs | B | Web page | Free | None needed |
| Own position, fuel, cargo | Noon reports, fleet tracker, manifest and bay plan (BAPLIE) | Internal | Email and CSV | Free | Master reports by Inmarsat-C |
| AIS | aisstream.io | C, supporting only | Websocket | Free, but new sign-ups were disabled when we checked (Dec 2026) | Noon reports |
| Port specs and status | Port websites, port agents, ports.csv | B or C | Manual entry, email | Free | Treated as unconfirmed |
| Fuel price | Carrier's own bunker desk quote; in the replay, OPIS Fujairah VLSFO via cost_sheet.csv | C | Manual | OPIS is a paid subscription with no published price; the agent does not need it because the carrier has its own quotes | Last price, flagged by age |
| Ship hire | Carrier's own charter party; in the replay, VHSS New ConTex via cost_sheet.csv | C | Manual | Charter party is already held | None needed |
| War-risk quote | Broker | B | Email | Free | Assumed band of 0.2 to 0.7% |
| Answer-key actions | Team's answer_key.csv (some rows cite Kpler, a paid service with no published price) | C | CSV, scoring only | Not integrated | None needed |
| Outbound formats | DCSA Port Call, Track & Trace and Bill of Lading standards; national Maritime Single Window through the agent; email | B | Templates | DCSA standards are free to use | Email |

Where the carrier already pays for StormGeo or Wärtsilä, the approved voyage instruction can also go to the ship as a route for the master to import. Shipper tools such as project44 and screening tools such as Windward are not needed, because the carrier already holds its own ships' data.

### D3. Step-by-step flow

- The watcher fetches a new document from an allowlisted site and stores it with its hash and publication time.
- The grader assigns a grade from the publisher; the extractor tags threat type, area and time.
- For a grade A document, the agent looks for a second, independent source. If it finds one, it raises an alert; if not, it opens a watch item for the duty desk.
- For each ship in the fleet, the agent checks whether its position or planned route enters the area. Each exposed ship gets its own card.
- It loads the ship's last noon report (position, speed, fuel on board), its cargo summary (boxes, reefers, DG) and its flag and ownership links.
- It loads port specs and statuses; a status older than 24 hours counts as unconfirmed (assumed limit).
- card_model.js computes the options, checks, fuel, cost, gates, pick, two-step plan, break-even and sensitivity.
- Templates draft the messages from the card's numbers.
- The card goes to the ops screen, the approvers are paged, and the deadline countdown starts; the backup approver is paged after 2 hours.
- Approvers approve, edit or reject each draft; the CSO signs any High-risk option; the master's acceptance or override is recorded.
- The gateway sends only approved messages and logs each send and acknowledgement.
- The monitor watches advisories, port replies, the ship's position and fuel, and any input change. Any material change issues a fresh card from the ship's current position; earlier approvals do not carry over.

### D4. Card layout

| Area | What it shows |
|---|---|
| Header | Card ID and version, model version and input hash, ship, position, issue time (UTC), deadline countdown, backup approver time |
| What happened | Headline, each source with grade, date and link, and how it was confirmed; look-ahead and stale-data flags |
| Recommendation | The two steps with costs, plan total, fuel need and margin for the whole plan, break-even closure length, the reason in one or two sentences, and what is not confirmed |
| Five options side by side | For the best candidate of each option: route, extra ship days, cargo delay, fuel need and margin, carrier, cargo and total cost, risk tier and reason, and status (recommended, allowed or blocked, with why) |
| Port detail | Every candidate port with its six checks, and cheaper blocked options with what would unblock them and what they save |
| Inputs | Every input with its value, status (sourced, assumed, switch) and source; changing one recomputes the card |
| Sensitivity | The three inputs that move cost most at ±20%, and whether the pick changes |
| Messages | Each draft with recipient, channel, approver, backup and deadline, and approve, edit and reject buttons |
| Approval log | Every action with who, role, time and result |

### D5. The fuel and loss model as code

The model is card_model.js (version 1.0.1, 559 lines, SHA-256 659356e0…bb23). The doc's formulas in B4 and B5 are copied from it, the demo runs it unchanged, and test_card_model.mjs checks it against the golden file worked_example_expected.json. The gate and the fuel check are the safety core:

```js
// Fuel check: the reserve is never planned away. A refuel stop is allowed only for the hold option,
// only at a bunker port outside listed waters, and only if the ship can reach it without touching the reserve.
const need = days(nm + position_error_nm, speed_kn) * burn + hold_days * burn_hold;
const margin = rob_t - need - reserve_t;

// Gate: what can be recommended.
if (risk.tier === "Critical") blocked("Critical risk");
if (risk.tier === "High" && !cso_accepts_high_risk) blocked("High risk without CSO sign-off");
if (!fuel.ok && !fuel.refuel) blocked("fuel below reserve and no refuel stop in reach");
for (const c of portChecks) if (c.blocking) blocked(c.name);

// Pick: the cheapest option that passes, at the high war-risk rate.
// Unconfirmed port: hold first for the review window, limited by fuel, then go.
```

The test also checks properties that must always hold: no Critical option is ever recommended; across fuel on board from 100 to 900 t, both speeds and both positions, every recommended plan keeps the reserve or is a hold with a reachable refuel stop; a full Salalah falls back to holding; and CSO sign-off plus confirmed reefer plugs at Khor Fakkan makes it the pick. Writing these edge-case tests found a real gap in version 1.0.0: a divert could be passed with a refuel stop at Duqm that the ship could not reach above its reserve. Version 1.0.1 fixes it; the worked example's numbers did not change.

### D6. Human approval points

| # | Decision | Who | If nobody answers |
|---|---|---|---|
| 1 | Promote a watch item (grade B only) to an alert | Duty ops manager | Stays a watch item |
| 2 | Accept the assumed inputs: closure length, war-risk rate, review window | Duty ops manager | Defaults stay, labelled assumed |
| 3 | Fuel on board and burn | Chief engineer, through the master | Last noon report, flagged with its age |
| 4 | Allow a High-risk option | CSO and master | Blocked |
| 5 | Record a port's confirmation of berth, reefer plugs and DG | Ops officer who received the reply | Stays unconfirmed; the hold step stays |
| 6 | Send the voyage instruction | Duty ops manager, CSO co-signs security content; head of network ops after 2 h | Not sent; ship keeps its safe position |
| 7 | Accept or override the instruction | Master (SOLAS V/34-1) | The master's own decision stands |
| 8 | Send the EoV notice to cargo owners | Commercial or legal (role assumed) and duty ops manager | Not sent |
| 9 | Send port and insurer messages | Duty ops manager; CSO for insurers | Not sent |
| 10 | Replace an approved card with a fresh one | Same approvers; no approval carries over | The old plan continues, flagged as superseded |

### D7. Critical and High flaws and how the design handles them

| Flaw (Part A) | Severity | How the design handles it | Not handled, because |
|---|---|---|---|
| F1 One IT estate (NotPetya) | Critical | The agent runs apart from core IT and only reads exports, so it cannot spread malware into them; the card is one static file that runs offline from a laptop or on paper; last fleet and port state are cached; Inmarsat-C reaches the ship | Restoring the carrier's booking and terminal systems is outside the agent |
| F2 Terminal IT outage | High | An outage is a port status: the port's operating check turns unconfirmed or failed, and a fresh card routes around it | The agent cannot clear a terminal's backlog |
| F3 Chokepoint blocked | High | Closure is a threat type; break-even between holding and diverting is on the card | Ships already in the queue have no option the agent can create |
| F4 Attacks close a route for months | High | Closure length is an input with a break-even; reroutes are named; Red Sea listings feed the risk tier | Redesigning services around the Cape is network planning, not a card |
| F5 Seizure | Critical | Seizure is a threat type; a ship with US, UK or Israeli links in listed Gulf waters is Critical and never recommended | The response after a seizure is the CSO's emergency plan |
| F6 War cover cancelled at 72 hours | High | P&I circulars confirm alerts; the cover-lapse date sits in the risk reason; war premium is costed; an insurer notice is drafted | Buying cover back is a broker negotiation; the card uses the assumed rate band |
| F7 GNSS and AIS interference | High | A 20 nm position buffer in the fuel check; own position from noon reports and the master; an AIS gap counts as unknown | The agent cannot detect spoofing of the ship's own GNSS; the bridge team can |

### D8. What the design borrows from Part C

| From | Borrowed as |
|---|---|
| Windward | A reason on every option and alert; AIS gaps treated as unknown; flag and ownership links in the risk tier |
| StormGeo and Wärtsilä | Listed areas as hard no-go inputs; one plan both ship and shore see; progress tracked against plan, which triggers a fresh card |
| project44 | The agent proposes, a named analyst decides; thresholds set by ops; a written root cause on every card; a hard time target |
| Flight dispatch | Two keys: ops approves, the master accepts or overrides; a numbered release (the card version); redispatch (the fresh card) |
| TradeLens | Nothing that needs other companies to join; DCSA standards and email instead of a shared platform |

### D9. Threat model

| Threat | How it could happen | Defence | What is left |
|---|---|---|---|
| Spoofed advisory | A fake UKMTO PDF by email or from a look-alike domain | Fetch only from allowlisted HTTPS domains; never alert on an emailed copy; second independent source; store the hash; nothing leaves without approval | A hacked official site would pass the first check; the second source is the backstop |
| AIS spoofing | False positions for our ship or others | Own position comes from noon reports and the master; AIS is grade C, supporting only; impossible jumps are flagged | Other ships' positions stay unreliable; the agent does not decide on them |
| Prompt injection | Text in an advisory, port reply or email tries to instruct the system | No language model in the default build; if the optional one is switched on, it has no tools, treats text as data and returns a fixed schema checked against the source; every number comes from card_model.js; messages are templates; a person approves each one | A wrong extraction could reach the duty desk, but it cannot send anything |
| Stale data | An old noon report, port status or price | Every input carries a timestamp; anything past its age limit shows amber and counts as unconfirmed; the replay filter enforces the decision time | A stale but plausible number can still pass if ops accept it |
| NotPetya-style outage | Malware takes down the carrier's network | No write access into carrier systems; the card runs offline; offline backups of the registry; a paper approval log; Inmarsat-C to the ship | Recovery time depends on the carrier's own IT |
| Forged approval | Someone approves as the duty manager | Named logins; append-only log chained by hashes; two people for any High-risk option | Shared accounts would defeat it; that is a policy matter |

### D10. Edge cases

| Case | What the agent does | In the demo |
|---|---|---|
| No safe port nearby | If no option passes the gates, the card says so, recommends holding outside listed waters and escalates to the CSO and master; nothing is sent | Fuel on board 150 t |
| No fuel at the nearest port | Refuel only at bunker ports outside listed waters that the ship can reach with its reserve intact; if Duqm has no fuel, the hold option refuels at Salalah | "Duqm has no fuel" switch |
| Ship trapped inside the Gulf | A ship at P1 holds at H1 first and its options are judged on the route after it leaves listed waters. A ship west of Hormuz is not in version 1's route table; the card shows no options and escalates to the duty ops manager and CSO. Adding Gulf positions is on the roadmap | Position P1 |
| Reefer or DG cargo | Reefer plugs block a port; delays over 21 days are flagged for reefers; DG acceptance is a confirm task and class 1 needs a UAE permit | Reefer count, confirmed-plug switches |
| Alternate port full | The yard check fails and blocks; the next option takes over | "Salalah yard full" switch |
| Seizure as well as strikes | Seizure is a threat type; a linked ship in listed waters is Critical | Links switch |
| Flag and ownership risk | Links raise the war premium by 1.5 and move listed routes to Critical | Links switch |
| GPS jamming | 20 nm position buffer; noon report position; master confirms | Position error input |
| No approval before the deadline | Nothing is sent; the ship keeps its safe position; the CSO is paged; the miss is logged | Deadline on the card |
| Situation changes mid-diversion | A fresh card from the ship's current position; old approvals lapse | "Fresh card: JWLA-033" switch |
| Ship loses its internet link | The instruction is short text that fits Inmarsat-C; the standing order is to hold outside listed waters; noon reports come by Inmarsat-C | Not modelled |

The fresh-card switch uses JWLA-033, which added Oman to the listed areas on 3 March (JWC, grade A). That is after the decision time, so it is labelled look-ahead and never used as a replay input. With Oman listed, Sohar, Duqm and Salalah become High risk and the hold option can no longer refuel outside listed waters, so without CSO sign-off no option passes and the card escalates. With CSO sign-off Salalah stays the pick at USD 7,163,931 (one war-risk block added) and the plan costs USD 7,466,807. JMIC Update 002 (2 March, grade A, also after the decision time) reported Khor Fakkan and Fujairah open at full capacity, which would turn their operating checks to pass on a fresh card.

### D11. Evaluation against what carriers did

We score only the eight answer_key.csv rows marked "scoring only". A step matches when carriers took the same card option for ships outside the strait by 8 March.

| Option | Scored rows | Rows |
|---|---|---|
| Continue | 0 |  |
| Hold | 3 | AK09 COSCO; AK13 16 ships holding (Kpler); AK18 Hapag-Lloyd LISBON EXPRESS (Kpler) |
| Divert | 4 | AK11 MSC End of Voyage; AK12 CMA CGM contingency ports; AK14 43 ships diverted (Kpler); AK17 MSC, 15 of 18 Gulf ships (Kpler) |
| Reroute | 0 |  |
| Turn back | 1 | AK08 several carriers, at least 15 ships |

| Step | Agent's option | Match | Share of scored rows |
|---|---|---|---|
| 1 | Hold up to 48 h | Yes: AK09, AK13, AK18 | 3 of 8 |
| 2 | Divert to Salalah | Yes: AK11, AK12, AK14, AK17 | 4 of 8 |

Both steps match actions carriers took. Three cautions keep this honest. First, a two-step plan gets two chances to match, so each step is scored on its own; a plan that always held would score 3 of 8 and one that always diverted 4 of 8. Second, no scored row names Salalah: CMA CGM's contingency ports are Fujairah or Khor Fakkan (inferred) and MSC's "next safe port" is unnamed. Carriers that diverted chose ports inside listed waters, which our gates block without CSO sign-off; with sign-off and confirmed plugs, the card picks Khor Fakkan for USD 2.49 million. Third, six of the eight rows are grade C: four from Kpler ship tracking and two from Lloyd's List, and AK08 was reported on 2 March, so the key itself is thin. Under a strict reading of the rule, AK09 (COSCO ships inside the Gulf) would not count; the seven remaining rows split hold 2, divert 4, turn back 1, and both steps still match.

### D12. Worked example

Inputs are the scenario in scenario_brief.md and the defaults in B4 and B5: MV Scenario Express at P2 (20.00N 62.00E) at 23:59 UTC on 1 March 2026, 14 knots, 600 t on board, 3,240 boxes (4,840 TEU) including 200 reefers and 40 DG boxes, no US, UK or Israeli links, End of Voyage invoked, no port confirmed, no CSO sign-off. The demo must reproduce these outputs exactly; worked_example_expected.json holds the full set.

| Output | Expected |
|---|---|
| Pick | Hold at P2 up to 48 h, then divert to Salalah |
| Step 1 cost | USD 302,876 (2 days × 151,438) |
| Step 2 cost | USD 6,813,931 |
| Plan total | USD 7,116,807 |
| Plan fuel | Need 90.9 t, margin 372.1 t above the 137 t reserve |
| Break-even closure | 45.0 days |
| Salalah lines | Ship −25,361; fuel −8,927; trucking 6,054,837; storage 113,068; reefer power 54,000; inventory 626,313 |
| Salalah split | Carrier −34,287; cargo 6,848,218 |
| Hold 60 days | USD 9,220,043 to 9,470,043 |
| Surcharge transfer | USD 8,280,000 |
| Derived | 4,840 TEU; 3,240 boxes; cargo USD 193,600,000; carrying USD 79,562 a day; holding USD 151,438 a day |
| Timeline (UTC) | Card 1 Mar 23:59; backup approver 2 Mar 01:59; deadline 2 Mar 05:59; hold until 3 Mar 23:59; ETA Salalah 5 Mar 11:38; original ETA Jebel Ali 3 Mar 20:46 |
| Sensitivity | Closure, trucking rates, road circuity; pick unchanged |
| Replay score | Step 1 hold 3 of 8; step 2 divert 4 of 8 |

### D13. Roadmap: 13 to 20 December, three people

| Day | Date | Usman (lead: card page, integration) | Dr Bright (data lane: detect, sources, ports) | justkiki (model, tests and evaluation) | Done when |
|---|---|---|---|---|---|
| 1 | Sun 13 Dec | Repo, CI running the golden test, demo page deployed | Watcher for UKMTO and JMIC: fetch, hash, store | Input validation and more property tests | Golden test green in CI |
| 2 | Mon 14 Dec | Card page: options, pick, steps | Source registry, grades, second-source rule | Edge-case switches tested | Card shows the golden numbers |
| 3 | Tue 15 Dec | Inputs panel with live recompute | Replay filter feeding the event panel | Sensitivity and break-even on the page | Replay runs end to end offline |
| 4 | Wed 16 Dec | Drafts, approval buttons, log | Noon report and fleet CSV parser; port status form | Evaluation script against the answer key | Approve and reject write to the log |
| 5 | Thu 17 Dec | Fresh card that supersedes the old one | Allowlist, hashes, stale-data flags | Gulf positions west of Hormuz (stretch) | A change mid-diversion issues a new card version |
| 6 | Fri 18 Dec | Layout polish, print view | Watcher dry run on live feeds, read only | Doc and model parity check | Feature freeze at 18:00 |
| 7 | Sat 19 Dec | Rehearsal, fixes | Fixes | Fixes; final golden file | Demo rehearsed twice |
| 8 | Sun 20 Dec | Demo live at least 1 hour before the deadline | Standby | Standby | Live |

What actually differed from the plan: Dr Bright lost power, so Usman built the data lane himself on 19 December, and the live watcher was cut, exactly as the cut order below says.

If the team falls behind, cut in this order: the live watcher (run the replay only), Gulf positions, the optional model (never needed), and DCSA message formats (keep email drafts).

### D14. The three biggest open risks

- **The cost ranking rests on assumed numbers.** Trucking rates and road circuity are assumed, and they are two of the three inputs that move cost most; closure length is the third. One real quote for trucking a box from Salalah to Jebel Ali would do more for the card's credibility than any other single fix.
- **Port facts are thin.** Reefer plugs, DG acceptance and yard space are unconfirmed for most candidates, and the pick depends on Salalah's plugs and on Oman to UAE roads and border posts clearing about 300 boxes a day (assumed). A standing list of alternate ports with confirmed specs, kept by the ops centre, would fix this.
- **Detection depends on PDFs.** UKMTO and JMIC publish PDFs without a feed, so a changed layout or a missed fetch means a missed alert. The watcher must raise its own alarm when a fetch fails, and the duty desk keeps reading the sites until the watcher has run clean for weeks.

## Sources

Grades follow the project's rules: A may trigger alerts; B supports; C supports and is labelled "unconfirmed" when it carries a claim alone; U is a lead only. Dates are the source's own; "read" dates are when we read an undated page.

### Grade A and official

| Source | Date | Used for |
|---|---|---|
| [UKMTO Advisory 003-26](https://www.ukmto.org/-/media/ukmto/products/20260228-ukmto_advisory_003-26.pdf?rev=710b60f8f5e84104ac02facdc95305f9) | 28 Feb 2026 | Military activity; AIS and electronic interference |
| [JMIC Advisory Note 001-26](https://www.ukmto.org/-/media/ukmto/products/001-jmic-advisory-note-28_feb_2026.pdf) | 28 Feb 2026 | Reported transit ban by VHF hails; no official closure |
| [JMIC Update 001](https://www.ukmto.org/-/media/ukmto/products/jmic-advisory-note-update_01_01_mar_2026.pdf?rev=23972d78c966469992955635ade7a80d) | 1 Mar 2026 | Threat CRITICAL; the replay's alert |
| [JMIC Update 002](https://www.ukmto.org/-/media/ukmto/products/update-002---001---jmic-advisory-note-28_feb_2026_final_corrected.pdf) | 2 Mar 2026 | Look-ahead: fresh-card illustration only |
| [JWC JWLA-032](https://hksoa.org/wp-content/uploads/2023/12/JWLA032_dated_18.12.2023.pdf) (copy hosted by HKSOA) | 18 Dec 2023 | Listed areas on the decision date |
| [JWC JWLA-033](https://www.skuld.com/493346/contentassets/ff2fb147fe834e62bd931883ebe2a2d5/jwc-listed-areas---hull-war-piracy-terrorism-and-related-perils---3-march-26.pdf) (copy hosted by Skuld) | 3 Mar 2026 | Look-ahead: fresh-card illustration only |
| [JMIC 008-25 Update 006](https://mscio.eu/media/documents/008_JMIC_Advisory_Note_11_JUNE_2025_Update__006.pdf) | 17 Jun 2025 | Persistent GNSS interference near Bandar Abbas |
| [IMO, verified gross mass](https://imo.org/en/OurWork/Safety/Pages/Verification-of-the-gross-mass.aspx) | Rule in force 1 Jul 2016 | SOLAS VI/2 |
| [IMO, Maritime Single Window](https://imo.org/en/MediaCentre/PressBriefings/Pages/Mandatory-Maritime-Single-Window-One-year-to-go-.aspx) | Mandatory from 1 Jan 2024 | Pre-arrival data |
| SOLAS V/34-1, master's discretion (text read on shipinspection.eu, a grade U copy) | Read 12 Dec 2026 | Master's authority |
| [US MARAD MSCI 2023-005A](https://www.maritime.dot.gov/msci/2023-005a-red-sea-hijacking) | Nov 2023 | Galaxy Leader hijacking (national alert, treated as A) |
| [14 CFR 121.533 (Cornell LII)](https://www.law.cornell.edu/cfr/text/14/121.533) | Current rule, read 12 Dec 2026 | Flight dispatch lesson |

### Grade B

| Source | Date | Used for |
|---|---|---|
| [Steamship Mutual L.478](https://www.steamshipmutual.com/l478-war-risks-notice-cancellation) | 1 Mar 2026 | War cover cancelled; alert confirmation |
| [Maersk ME11 and MECL notice](https://www.maersk.com/news/articles/2026/03/01/me11-mecl-rerouting-cape-of-good-hope-march) | 1 Mar 2026 | Suspension of Hormuz crossings; confirmation |
| [Hapag-Lloyd suspension notice](https://www.hapag-lloyd.com/en/services-information/news/2026/02/suspension-of-strait-of-hormuz-transits-due-to-security-closure.html) | Undated (date conflict, see work log) | Confirmation |
| [MSC shelter order](https://www.msc.com/en/newsroom/customer-advisories/2026/march/middle-east-security-measure-for-transits-in-the-strait-of-hormuz-and-bab-el-mandeb) | 1 Mar 2026 | Confirmation |
| [CMA CGM Middle East updates](https://www.cma-cgm.com/news/5344/middle-east-situation-updates) | Advisories 1 and 2, 28 Feb 2026 | Shelter order; surcharge scale |
| [MSC End of Voyage notice](https://www.msc.com/en/newsroom/customer-advisories/2026/march/important-notice-end-of-voyage-declaration-for-shipments-to-the-arabian-gulf) | 3 Mar 2026 | Look-ahead: context in Part A; answer key AK11 |
| [MSC Aries update](https://www.msc.com/en/newsroom/customer-advisories/2024/april/msc-aries-incident-update) | 16 Apr 2024 | Seizure precedent |
| [Hapag-Lloyd, Gemini launch](https://www.hapag-lloyd.com/en/company/press/releases/2025/01/gemin-cooperation-launches-operations.html) | 31 Jan 2025 | Hub-and-spoke example |
| [Maersk, TradeLens closure](https://www.maersk.com/news/articles/2022/11/29/maersk-and-ibm-to-discontinue-tradelens) | 29 Nov 2022 | TradeLens lesson |
| [Maersk Q2 2017 interim report](https://investor.maersk.com/news-releases/news-release-details/interim-report-q2-2017) | 16 Aug 2017 | NotPetya impact |
| [DP World Australia statement](https://www.dpworld.com/australia/news/releases/media-statement-update-on-cybersecurity-incident/) | Nov 2023 | Terminal IT outage |
| [UNCTAD](https://unctad.org/press-material/disruptions-key-global-shipping-route-suez-canal-panama-canal-and-black-sea-signal) | 22 Feb 2024 | Red Sea and Suez transit falls |
| [DCSA documentation](https://dcsa.org/documentation) | Read 12 Dec 2026 | The eleven DCSA standards |

### Grade C (supporting)

| Source | Date | Used for |
|---|---|---|
| [OPIS Global Marine Fuels Report](https://www.opis.com/wp-content/uploads/2026/01/20260302_OPISContext_GlobalMarineFuelsReport.pdf) | Fujairah VLSFO assessed 27 Feb 2026; copy dated 2 Mar | Fuel price USD 515/t (watch flag) |
| [VHSS New ConTex week 9](https://www.hellenicshippingnews.com/wp-content/uploads/2026/02/New-Contex-Commentary-2026-week-09.pdf) | 26 Feb 2026 | Hire USD 66,572 a day |
| [Hellenic Shipping News valuation](https://www.hellenicshippingnews.com/?p=1122720) | 10 Feb 2026 | Basis for the assumed hull value |
| [S&P Global, war-risk rates](https://www.spglobal.com/energy/en/news-research/latest-news/shipping/061925-insurance-rates-jump-in-middle-east-conflict-zones-amid-iran-israel-attacks) | 19 Jun 2025 | Basis for the assumed 0.2 to 0.7% band |
| [S&P Global, Ever Given](https://www.spglobal.com/commodityinsights/en/market-insights/latest-news/shipping/062521-shipping-agreement-reached-to-release-ever-given-but-cargo-deliveries-hinge-on-claims-division) | 25 Jun 2021 | GA precedent (unconfirmed) |
| [Kpler analysis](https://www.kpler.com/blog/strait-of-hormuz-disruption-which-container-vessels-are-trapped-waiting-or-diverting) | 4 Mar 2026 | Answer-key rows AK13, AK14, AK17, AK18 (scoring only) |

### Vendor pages (Part C only)

| Source | Date |
|---|---|
| [Windward risk and compliance](https://windward.ai/solutions/risk-and-compliance/) | Read 12 Dec 2026 |
| [Windward, Mind the AIS gap](https://windward.ai/blog/mind-the-ais-gap/) | 20 Nov 2019 |
| [StormGeo BVS routing](https://www.stormgeo.com/bvs-routing/) | Undated |
| [Wärtsilä Voyage Optimiser](https://www.wartsila.com/marine/products/fleet-optimisation/voyage-and-ports/voyage-optimiser-tool) | Read 12 Dec 2026 |
| [project44 press release](https://www.project44.com/press-releases/project44-launches-ai-ocean-exceptions-agent-to-autonomously-resolve-rolled-container-disruptions) | 2 Mar 2026 |

### Grade U (leads only, never alerts or evidence)

| Source | Date | Lead for |
|---|---|---|
| [Reuters via Insurance Journal](https://www.insurancejournal.com/news/international/2024/02/08/759917.htm) | 8 Feb 2024 | Linked ships paid 25 to 50% more (basis of the assumed 1.5 multiplier) |
| [Arab News](https://www.arabnews.com/node/2634889/amp) | 1 Mar 2026 | Jebel Ali halt; NYK, MOL and K Line actions; Hapag-Lloyd date |
| [ShipUniverse model ship](https://www.shipuniverse.com/a-containership-is-stuck-at-sea-for-21-days-longer-than-planned-what-runs-out-first/) | Read Dec 2026 | Burn rates behind vessel_profile.csv |
| Bayut (Dubai to Salalah 1,226 km) and Rome2Rio (Sohar to Jebel Ali 214 km) | Read 12 Dec 2026 | Road circuity check |
| [aisstream.io](https://aisstream.io/) | Read Dec 2026 | Free AIS; sign-ups disabled |

## Work log

We read every project file first, then graded external sources with grade A and B before anything else, and built the model, the golden test and the demo from one formula file. The biggest weaknesses are assumed trucking costs, thin port data and a small, mostly grade C answer key. Nothing in the replay uses information published after the decision time, except where it is labelled look-ahead for illustration.

### What we read

All project files: capstone_prompt.md, README.md, scenario_brief.md, vessel_profile.csv, ports.csv, route_distances.csv, route_distance_method.py, cost_sheet.csv, hormuz_event_timeline.csv (65 rows), answer_key.csv (19 rows) and port_status_by_date.csv. External sources are listed above with links, grades and dates.

### What we built

The model (card_model.js), the golden summary and file, the test, the replay filter, the route extension and the demo page, all in agent_mvp/. Running `node test_card_model.mjs` checks the golden numbers and the safety properties; it passes on version 1.0.1. The demo imports the same file, shows its SHA-256 check and its golden-file check on load, and was tested in Chrome at 400, 700 and 1,280 px with no script errors.

### Key decisions and why

| Decision | Why |
|---|---|
| Reroute means the Red Sea landbridge via Jeddah | No sea route into the Gulf avoids Hormuz; the Cape reroute only helps Europe-bound cargo |
| Two-step plan: hold, then go | An unplanned call needs berth, plugs and cargo acceptance confirmed; holding 48 h outside listed waters is cheap and keeps options open |
| Rank by total cost to ship and cargo, at the high war-risk rate | With End of Voyage the carrier's own line favours diverting regardless of what it costs cargo; the high rate is the cautious choice |
| Unconfirmed reefer plugs block a port; unconfirmed DG does not | Reefers cannot wait without power; DG boxes can stay on board |
| Hold in place at P2, not at H1 | P2 is already outside listed waters; H1 is 106 nm away for no gain |
| Plan costed at 14 kn | So the 18 kn option is compared against the same baseline |
| Surcharge shown but kept out of totals | It moves money between parties without creating cost |
| Closure length 60 days as a planning horizon, with break-even | Nobody knew the closure length on 1 March; the break-even lets ops judge |
| Templates, not a language model, for drafts | Free, reproducible, and immune to prompt injection |
| Refuel stops only for holding, only if reachable above the reserve | Found by the edge-case tests: version 1.0.0 could pass a divert with an unreachable refuel stop. Fixed in 1.0.1; worked-example numbers unchanged |
| Sanctions lists and the US MARAD alert treated as grade A | Official, but not in the project's grade list. The team should confirm |

### README conflicts carried forward

| Conflict | How we handled it |
|---|---|
| Hapag-Lloyd suspension date: notice undated; live ticker says 3 Mar; Arab News (U) says 1 Mar | Not relied on; the alert's confirmation rests on Maersk and L.478 (B, 1 Mar) |
| Maersk suspension published 1 Mar, not 2 Mar | Used 1 Mar |
| JWLA-033 did not add Djibouti | Fresh-card switch lists only Oman's ports |
| Truce end: Wikipedia 6 to 12 Jul against UKMTO's MOU expiry on 17 Aug | After the replay; not used |
| Hormuz transits 3 to 5 Dec: S&P 0, NCAGS about 33 a day, UKMTO 178 a week | After the replay; not used |
| Singapore VLSFO 822.50 against 670 | Not used; all options use Fujairah VLSFO |

### Look-ahead audit

replay_filter.py keeps 16 of 65 timeline rows, 15 of 43 cost rows, 13 of 25 port-status rows and 7 of 19 answer-key rows as inputs, and finds no look-ahead that breaks the rules. Watch flags: the Fujairah fuel price of 27 Feb survives only in a copy dated 2 Mar; the Hapag-Lloyd date rests on grade U; four grade U input rows are leads only; port specs were read in Dec 2026 and assumed unchanged. Items after the decision time appear only as labelled context: MSC's End of Voyage (Part A), JWLA-033 and JMIC Update 002 (fresh-card illustration), project44's release (Part C), and the answer key (scoring only).

### What we could not verify

- A war-risk quote for 1 March 2026; the 0.2 to 0.7% band is the team's assumption.
- Alternate-port tariffs; reefer plugs at Khor Fakkan, Sohar, Duqm and the Indian ports; Salalah's DG rules; Sohar's status on 28 Feb and 1 Mar; specs for Mundra, Nhava Sheva and Colombo.
- Fuel prices at Salalah, Sohar and Khor Fakkan; a primary source for burn and tank size.
- Road distances beyond two grade U checks, including Khor Fakkan to Jebel Ali; trucking rates, border fees, port clearance and storage rates (all assumed).
- Air and rail cost per tonne-km: the network blocked the US Bureau of Transportation Statistics, so Part A quotes no figure.
- EASA's conflict zone bulletin page (fetch failed) and IMF PortWatch's FAQ (no readable content).
- project44's speed claims (vendor only). An earlier read attributed the quote "every alert includes transparent reasoning" to Windward; on re-check the page did not contain it, so Part C quotes the sentence the page does contain.
- JMIC 008-25 Update 006: the file name says 11 June 2025 but the document is dated 17 June 2025; we use 17 June.

### Where we were unsure

- Whether Omani roads and borders can move 3,240 boxes at about 300 a day; the pick depends on it.
- Whether carriers restart free time at the End of Voyage port; detention is assumed zero.
- CMA CGM's contingency ports in AK12 (Fujairah or Khor Fakkan) are inferred.
- For a ship at P1, the pick is costed on the direct route while its fuel check uses the route via H1, so cost is understated by up to about 65 nm of sailing.
- The hold option double counts about 15 t of fuel during the Duqm detour.
- General average share ignores freight at risk, so 79.5% is an upper bound.
- The demo's coastlines and roads are schematic; distances come from the route files, not the map.
