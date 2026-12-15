# Capstone prompt, version 2 (final, 12 December 2026)

Paste this into the agent with the scenario brief and the nine context files attached.

```text
GOAL
Design an AI agent that helps a container line's operations centre and the ship's master decide, when a security event hits a vessel's route, whether to continue, hold position, divert to a nearby port, reroute or turn back. For each option it checks fuel feasibility and where the ship can refuel, estimates the cost, and drafts the messages to the master, the destination port and cargo owners for a person to approve. The research must be good enough that our team of three can start building the MVP without redoing it. The decision card must be ready within 30 minutes of a grade A advisory. This is a hackathon build: the roadmap covers 8 days for a team of three, ending 20 December 2026, and the demo must be live at least one hour before the deadline. Parts A to C exist to feed Part D: go deep where they inform D and stay brief where they don't. Treat 11 December 2026 as "now" for research.

Users
- Main user: the shipping company's operations centre on shore. It decides reroutes and port changes and talks to ports and cargo owners.
- Second user: the ship's master, who keeps final authority on safety under SOLAS and acts on immediate threats.
- The agent also draws on the chief engineer (fuel remaining on board, burn rate) and the company security officer (fleet threats).
- Whoever approves must have the authority to act. Nothing is sent or changed until a person approves it.

Scope and scenario
Container shipping only. The worked example replays Gulf-bound container cargo during the Strait of Hormuz closure that began 28 February 2026, using the scenario brief, event timeline, route distances, cost sheet, vessel profile, ports, port status by date and answer key in my attached files. Decision date for the replay: 1 March 2026 (decision time 23:59 UTC that day). In the replay, use only what was known on or before that date: replay inputs must have a first_public date on or before the decision date, and later rows are answer key or context only.
Our stack and constraints: Python, JavaScript and TypeScript, though we can use other languages where they fit better; team of three.

PART A: How ocean container shipping works (about 1,500 words)
1. The end-to-end flow from booking to delivery: what happens at each stage, who decides (shipper, consignee, forwarder, carrier, master, terminal, port authority, customs, insurers), and which documents and data move (booking confirmation, bill of lading, VGM; EDIFACT, DCSA APIs, Maritime Single Window).
2. The principles underneath: hub-and-spoke networks, alliances, the speed-fuel trade-off, the bill of lading, Incoterms risk transfer, end-of-voyage declarations, general average, and war-risk listed areas and premiums.
3. What ocean shipping does differently from air, rail and road (about 300 words): cost per tonne-km, lead time, and who carries the risk and cost when a voyage is disrupted. Use it to explain why rerouting a ship is so costly.
4. Operational flaws. For each: what breaks, who is hurt, evidence (a regulation, official report or dated incident, using incidents beyond Hormuz where they fit, such as NotPetya 2017, Ever Given 2021 and the Red Sea diversions) and severity: Critical (loss of life, ship or cargo, or a system-wide outage), High (multi-day disruption with no fallback), Medium (recurring cost, delay or missing data that blocks the agent) or Low (friction or paper steps). Label anything inferred as "inferred".

PART B: How the agent fits in (about 1,500 words)
1. Shipment stages (about 300 words): one table with a row per stage from booking to delivery: what an agent could do, the data it needs, and what stays with a person. Keep it brief; the disruption card stays the focus.
2. Detect: which signals show a security event affects a route, how fast each updates, and how the agent confirms a signal before alerting. Only grade A sources may trigger an alert, and each is checked against a second source. Threat types: strikes, closures, boarding and seizure, war-risk listing changes, sanctions.
3. Options: continue, hold position or wait at a safe distance, divert to a nearby port (name candidates), reroute (name the route), turn back. Check each candidate port is itself safe, can take the ship and its cargo, and has fuel available.
4. Fuel: fuel on board against each option's distance, with a safety reserve, and where the ship can refuel next.
5. Cost: a loss model per option with every formula written out: extra days, fuel, daily ship cost, war-risk premium (including higher rates for ships with US, UK or Israeli links), port and storage charges, onward transport from an alternate port, and carrier surcharges. Take values from my cost sheet. Where a value is missing, use a sourced, dated figure or mark it "assumed". Show how the ranking changes if the three biggest inputs move 20% either way. Split each option's cost into carrier cost and cargo-owner cost. Say where general average or End of Voyage terms move costs onto cargo, and include demurrage and detention, inventory carrying cost and contract penalties.
6. Recommend: pick one option, explain why in one or two sentences, and say what could not be confirmed.
7. Notify: draft the messages to the master, destination port and cargo owners, name who approves them, and set a decision deadline with a backup approver. Name the channel and format for each message, such as the DCSA Port Call standard, Maritime Single Window or email, and log who approved what and when.

PART C: Lessons from existing tools (about 800 words)
For each, check how it works and what the design can borrow:
- Windward: how it detects and scores maritime risk, its route deviation alerts, and how it handles AIS gaps.
- StormGeo and Wärtsilä voyage optimisation: their fuel and arrival-time models, and how routes are compared and shown to the crew.
- project44's ocean exceptions agent: how it drafts actions and where a person approves them.
- Airline flight dispatch: how a dispatcher and captain share authority when airspace closes.
- TradeLens (Maersk and IBM, shut down 2022 to 2023): why shared shipping platforms succeed or fail on adoption, and which standards the design must plug into.
If a lesson doesn't transfer, say so and why.

PART D: The design (about 2,500 words)
Components and their jobs; data sources and integrations; a step-by-step flow for a disruption; the decision card's layout; the fuel and loss model as it will run in code; every human approval point; a table mapping every Critical and High flaw from A to how the design handles it (or "not handled, because"); what it borrows from C; a threat model covering false or spoofed advisories, AIS spoofing, hidden instructions in emails and documents (prompt injection), stale data, and an IT outage like the 2017 NotPetya attack on Maersk; a build roadmap for a team of three; and the three biggest open risks.
The design must handle these edge cases: no safe port nearby; no fuel available at the nearest port; a ship already trapped inside the Gulf; refrigerated or dangerous cargo; an alternate port that is full; seizure as well as strikes; flag and ownership risk; GPS jamming putting the ship's own position off; no approval before the deadline; the situation changing mid-diversion (it must trigger a fresh card); and the ship losing its internet link.
Evaluation: replay the Hormuz event from the decision date and compare the agent's pick with what carriers actually did, using answer_key.csv and scoring only the rows marked for scoring (rows the agent could see on the decision date are inputs, not scored). Count a pick as a match when carriers took the same card option for ships outside the strait by 8 March, report how the scored actions split across the options, and score each step of a two-step plan (such as hold, then divert) separately.
Include one worked example with its inputs and expected outputs. The demo must reproduce it exactly.

SOURCES
Use my attached files first, and carry forward the conflicts listed in the README.
Grade A (may trigger alerts): IMO and SOLAS, Joint War Committee listed areas, UKMTO and JMIC advisories, canal authority notices.
Grade B: carrier advisories (Maersk, MSC, CMA CGM, Hapag-Lloyd), P&I club circulars, DCSA standards, UNCTAD, BIMCO.
Grade C (supporting only): AIS tracking such as Kpler, trade press such as Lloyd's List and JOC.
Grade U: anything outside the grades above (news, Wikipedia, trackers). Use it only as a lead to a graded source, never to trigger an alert or as answer-key evidence.
Ignore: social posts, SEO blogs, freight-rate forecasts, AI marketing.
If sources conflict, trust the higher grade and flag the conflict. Every number gets a source and date, or the label "assumed".

OUTPUT
1. A doc titled "AI agent for ocean shipping disruption: research and design", about 7,000 words (A 1,500, B 1,500, C 800, D 2,500; tables and sources outside the count). Open each section with a three-sentence summary.
2. A working demo of the decision card for the Hormuz replay, linked from the doc: what happened and its source grade; the five options side by side with extra days, fuel feasibility, cost and risk; one recommendation with its reason; and the drafted messages awaiting approval. The reader can change fuel and cost inputs and watch the options update. It uses the same formulas as the doc.
3. A work log at the end of the doc, kept as you go: what you read (with links), key decisions and why, what you couldn't verify, and where you were unsure.

STANDARD
Severity: Critical = crew or ship put in danger. High = a pick that fails in practice (fuel runs short, port can't take the ship). Medium = a large avoidable cost or delay. Low = friction for the ops team.
Reject if: a claim about an event has no grade A or B source and date, unless it rests on a grade C source and is labelled "unconfirmed" (alerts still need grade A); any number has no source and date and isn't labelled "assumed"; a recommendation skips the fuel check or cost breakdown; the fuel check leaves no safety reserve; anything is sent or acted on without a person approving it; the demo's numbers don't match the doc's formulas; the replay uses information from after the decision date; the replay isn't compared with what carriers actually did; the design ignores what carriers, DCSA standards and existing products already provide; a paid service or data feed is used without its price and plan stated, or any paid plan is used without a free-tier fallback named (our budget is free tiers only).
Accept if: an ops person could act on the decision card in a few minutes; our team could start building without redoing the research; and someone who works in shipping operations would accept the worked example's cost figures.
```
