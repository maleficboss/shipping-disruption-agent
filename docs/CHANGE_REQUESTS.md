# Change requests between lanes

When you need something changed in a folder someone else owns, add a row here and tell them. The owner makes the change and marks it done.

| Date | From | To (owner) | What and why | Status |
|---|---|---|---|---|
| 15 Dec 2026 | Usman | Usman | INTERFACES section 6: the CSO always co-signs the voyage instruction (design doc B7 and D6); `/api/decision` also takes `inputs`; `/api/send` also takes `card_version`; new `/api/clock` and a `replay_time` log column. No change to anyone else's files | Done |
| 16 Dec 2026 | Usman | Usman | INTERFACES section 6: how refusals look; `draft_text` must be the current text; two approvals need two different people; the duty ops manager backs up the insurer notice after 2 hours; only the issued card version can be approved. No change to anyone else's files | Done |
| 16 Dec 2026 | Usman | Usman | INTERFACES section 6: a `note` field for the master's reason, the outbox folder layout, and every reason a release is refused. No change to anyone else's files | Done |
| 16 Dec 2026 | Usman | Usman | INTERFACES sections 5 and 6: where the monitor's inputs come from (`service/overrides.json`), a version number anyone has acted on is never reused, and `pick` can be `null`. justkiki: `card_latest.json` keeps the shape you have | Done |
| 16 Dec 2026 | Usman | Usman | INTERFACES section 4: the sample report is now at the decision time (it was 08:00, which clashed with scenario_brief.md), and a new `flags` list names anything missing. No change to anyone else's files | Done |
| 16 Dec 2026 | Usman | Usman | INTERFACES section 6: when the `missed_deadline` row is logged (the voyage instruction was not released in time) and what the CSO alert is (a banner on the page). No change to anyone else's files | Done |
| 19 Dec 2026 | Usman (pipeline lane, taken over from Dr Bright) | Usman | INTERFACES section 2: `ports.json` `facts` leaves out the `note` column of `ports.csv`, because the Fujairah and Salalah notes describe events after the decision time (bunker force majeure on 4 to 5 Mar; liquid terminals suspended about 3 Mar), which would be look-ahead in a replay file. The page does not read `facts`, so nothing else changes. Confirm, or update INTERFACES to say so | Done |
