# Scenario brief: Hormuz replay, decision at 23:59 UTC on 1 March 2026

The ship, carrier and cargo are fictional. The events, prices, ports and distances are real and come from the other files. Every value below has a status: **sourced** (with the file or source it comes from) or **assumed** (a team choice to confirm or replace). Nothing here was published after 1 March 2026, apart from the reference ship's specifications, which don't change over time.

## The ship

| Item | Value | Status | Source or reason |
| --- | --- | --- | --- |
| Name | MV Scenario Express (fictional) | assumed | |
| Size | 6,500 TEU | assumed | Team decision, 12 Dec 2026; matches the New ConTex class (vessel_profile.csv) |
| Length × beam, deadweight | 293 m × 40 m, 72,982 t | sourced | Hapag-Lloyd's page for Le Havre Express, a 6,350 TEU reference ship (vessel_profile.csv) |
| Built | 2009 | assumed | Same year as the reference ship |
| Laden draught | 14.0 m | assumed | Team decision; inside MAN's 12–15 m range for this class (vessel_profile.csv) |
| Flag | Liberia | assumed | |
| Owner and operator | Greek non-operating owner, time-chartered to a European container line | assumed | No US, UK or Israeli links, so the standard war-risk rate applies. Change this to test the higher rate for linked ships. |
| Hull value | USD 50 million (range 45 to 52 million) | assumed, derived from a sourced figure | Rio Grande (4,253 TEU, built 2008) was valued at USD 34 million on 10 Feb 2026 ([Hellenic Shipping News weekly valuations](https://www.hellenicshippingnews.com/?p=1122720), grade C). That is about USD 8,000 per TEU, or USD 52 million for 6,500 TEU. Rounded down because larger ships cost less per TEU. Used for the war-risk premium: premium = rate × hull value. |
| Daily ship cost | USD 66,572 per day | sourced | New ConTex 6,500 TEU, 12-month hire, 26 Feb 2026 (cost_sheet.csv) |
| Reefer plugs on board | 400 | unverified | Model-ship figure (vessel_profile.csv) |

## Position and voyage at the decision time

- **Decision time:** 23:59 UTC on 1 March 2026. The agent may use only rows with `first_public` on or before 1 March 2026 and `replay_use` = `input`.
- **Position:** P2, 20.00N 62.00E, in the Arabian Sea on the India and Colombo track. This is outside both war-risk listed areas in force that day (JWLA-032).
- **Last port:** Colombo. **Next port:** Jebel Ali, 627 nm away through the Strait of Hormuz, about 1.9 days at 14 knots (route_distances.csv).
- **Speed:** 14 knots service speed; 18 knots available.
- **Communications:** VSAT broadband, with Inmarsat-C as a text-only backup if the broadband link drops (assumed).

## Fuel

| Item | Value | Status | Source or reason |
| --- | --- | --- | --- |
| Fuel on board | 600 t VLSFO | assumed | Bunkered at Colombo for this leg plus a margin. Enough for every option on the card, but a long hold uses the margin up, so the card has to say where and when the ship refuels. |
| Burn at 14 kn / 18 kn / holding | 45.5 / 85.0 / 10.3 t per day | assumed | vessel_profile.csv (scaled model-ship figures, cross-checked there) |
| Safety reserve | 137 t | assumed | 3 days at the 14-knot burn (vessel_profile.csv) |
| Tank capacity | 6,000 t | assumed | vessel_profile.csv |
| Last known fuel price | USD 515 per tonne, Fujairah, 27 Feb | sourced | cost_sheet.csv |

## Cargo

| Type | Boxes | TEU |
| --- | --- | --- |
| 20 ft dry | 1,600 | 1,600 |
| 40 ft dry | 1,400 | 2,800 |
| 40 ft reefer | 200 | 400 |
| 20 ft dangerous goods, IMDG classes 3, 8 and 9 | 36 | 36 |
| 20 ft dangerous goods, IMDG class 1.4S | 4 | 4 |
| **Total** | **3,240** | **4,840** |

- All cargo is for UAE consignees and was booked to Jebel Ali (assumed).
- The 200 reefers need 200 plugs, both on board and at any port where they are landed.
- The 4 class 1 boxes need UAE government permission at Khor Fakkan (ports.csv), so landing them there is not automatic.
- **Cargo value (assumed):** USD 40,000 per dry or dangerous-goods TEU and USD 80,000 per reefer box, about USD 194 million in total.
- **Inventory carrying cost (assumed):** 15% of cargo value a year, about USD 80,000 a day across the whole cargo. This is the cargo owners' cost of delay.
- **Contract penalties:** none in the bill of lading terms (assumed). The cargo owners' delay cost is the inventory carrying cost.
- **Freight surcharges:** the operating line applies an emergency surcharge on the scale CMA CGM announced on 28 Feb: USD 2,000 per 20 ft, 3,000 per 40 ft and 4,000 per reefer (cost_sheet.csv; the scale is an assumed stand-in for the fictional line).

## People and approvals

| Role | Who | What they do on the card |
| --- | --- | --- |
| Approver | Duty operations manager, the line's operations centre | Accepts the recommended option or picks another, and approves every outgoing message |
| Backup approver | Head of network operations | Takes over if the approver hasn't answered within 2 hours (assumed) |
| Master | Ship's master | Final say on safety under SOLAS; can act at once on an immediate threat without waiting for the card |
| Chief engineer | On board | Confirms fuel on board and burn in each noon report |
| Company security officer | Shore | Confirms threat reports and the war-risk position with insurers |

- **Decision deadline:** 6 hours after the card is issued (assumed).
- **Messages the card drafts:** to the master, to the destination or alternate port's agent, and to the cargo owners.
