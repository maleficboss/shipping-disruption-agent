# Demo script: Hormuz decision card

About 4 minutes 40 seconds, in nine steps. Usman drives. Dr Bright plays the duty operations manager and justkiki plays the CSO; if either cannot join, Usman types their name, because the page asks for a typed name rather than a login, and says so out loud.

Every on-screen text quoted below was checked against the page and the approval service on 19 December 2026. The times are targets for rehearsal. "Section" means the link of that name in the bar under the header.

## Before you start (not timed)

1. Reset any earlier rehearsal. Stop the server and the monitor if they are running, then from the repo root:

   ```sh
   rm -rf service/approvals.sqlite service/outbox
   git checkout -- data/out/card_latest.json data/out/fleet_state.json service/overrides.json
   ```

2. Open three terminals at the repo root (Git Bash or WSL on Windows):
   - Terminal 1: `python service/server.py`
   - Terminal 2: `python service/monitor.py` (it should print "No change: the current card stands.")
   - Terminal 3: leave it free. You paste one command into it in step 6 and another in step 7, so keep both ready to copy:
     `ls service/outbox/*/` and `echo '{"extra_listed_ports": ["Sohar", "Duqm", "Salalah"]}' > service/overrides.json`
3. Tab A: http://localhost:8000/web/. Check that the chips read "Card HMZ-FA7D2F0F, version 1", "card_model.js SHA-256 matches the doc" (green) and "Reproduces the doc's worked example exactly" (green), and that the Messages section shows "Log chain verified (0 rows)".
4. Tab B, in a private window: https://maleficboss.github.io/shipping-disruption-agent/. Check both chips are green and that What happened shows the red-bordered alert box, not a grey "Pipeline data not loaded" note. This tab is used for the score in step 8 and is the fallback if the local service fails.
5. Zoom the browser to 110 to 125% so the tables read on a shared screen.

## The script

| # | Time | Step | On screen |
|---|---|---|---|
| 1 | 0:00 to 0:25 | The problem | Tab A, top of the page |
| 2 | 0:25 to 1:00 | The event as the agent saw it | What happened |
| 3 | 1:00 to 1:40 | The card and its recommendation | Recommendation, then Five options |
| 4 | 1:40 to 2:10 | Change fuel on board | Inputs |
| 5 | 2:10 to 3:00 | Approvals, the two-person rule and a refused role | Messages |
| 6 | 3:00 to 3:20 | Release to the outbox | Messages, then terminal 3 |
| 7 | 3:20 to 3:55 | JWLA-033 issues a fresh card | Terminal 3, then tab A |
| 8 | 3:55 to 4:20 | The score against carriers | Tab B, Replay score |
| 9 | 4:20 to 4:40 | Close | Tab A, top of the page |

### 1. The problem (0:00 to 0:25)

**On screen:** tab A, the header and the chips.

**Say:** "On 1 March 2026 the Strait of Hormuz closed to shipping. A container line with ships heading for the Gulf had hours to decide, for each ship, whether to continue, hold, divert, reroute or turn back, and every choice has a fuel limit, a cost to the ship and the cargo, and a safety risk. This agent builds that decision as one card, replayed exactly as things stood at 23:59 UTC on 1 March, using only what was public by then. The two green chips mean the page checked its formula module against the hash in our design doc, and reproduced the doc's worked example exactly, when it loaded."

### 2. The event as the agent saw it (0:25 to 1:00)

**On screen:** click What happened.

**Point at:** the red-bordered alert box: "Alert raised by JMIC Update 001 to Advisory Note 001-26 (JMIC, grade A, 2026-03-01) and confirmed by a second, independent source from a different publisher: MSC customer advisory (MSC, grade B, 2026-03-01) and Maersk advisory (Maersk, grade B, 2026-03-01)." Then the line "16 of 65 timeline rows", the grade badges on each row (C rows tagged "unconfirmed", U rows tagged "lead"), and the "Watch items" line under the list.

**Say:** "Every source is graded. Only grade A, the official advisories such as JMIC and UKMTO, can raise an alert, and only when a second source from a different publisher confirms it. Here JMIC's update raised it and MSC's shelter order and Maersk's suspension confirmed it. Carrier notices on their own are only watch items, and the line under the list says why each one didn't count. The filter kept 16 of 65 timeline rows; everything published after 1 March stays out."

### 3. The card and its recommendation (1:00 to 1:40)

**On screen:** click Recommendation. Point at the two steps, the plan total, the Fuel and Break-even lines and the magenta route on the map. Then click Five options and sweep across the five columns.

**Point at:** "Hold position at P2, outside listed waters, for up to 48 h while Salalah confirms berth, reefer plugs and cargo acceptance." (USD 302,876), "Divert to Salalah unless a grade A source reports the strait reopened." (USD 6,813,931), plan total USD 7,116,807, "Need 90.9 t; 372.1 t above the 137 t reserve", and "Cheaper than holding only if the strait stays shut longer than 45.0 days".

**Say:** "The pick is a two-step plan: hold outside the listed waters for up to 48 hours while Salalah confirms it can take 200 reefers, then divert there, for 7.12 million dollars across ship and cargo. Holding for the whole 60-day closure we assumed would cost 9.47 million, and diverting only wins if the closure lasts more than 45 days. Every cheaper port is blocked, by listed waters without the CSO's sign-off or by reefer plugs nobody has confirmed, and the card says which. Fuel is checked against a 137-tonne safety reserve on every option."

### 4. Change fuel on board (1:40 to 2:10)

**On screen:** click Inputs. In "Fuel on board", type `200` and press Tab. Scroll up to the recommendation. Then type `150` and press Tab. Then click "Reset to the worked example".

**Point at:** at 200 t the pick becomes "Hold position until the strait reopens." at USD 9,470,043, with the Fuel line "642.6 t short of keeping the 137 t reserve over the whole plan, so it refuels at Duqm before the reserve is reached". At 150 t: "No option passes the gates: hold position and escalate to the CSO and master." with every option's blocker listed.

**Say:** "Every input carries its source or the word assumed, and changing one recomputes the whole card with the same formula module. With 200 tonnes on board, Salalah is out of reach with the reserve kept, so the card holds and refuels at Duqm. At 150 tonnes nothing passes, and the card says so and hands the decision to the CSO and the master instead of guessing. A changed card is a what-if, so nobody can approve it; I'll reset to the issued card."

### 5. Approvals, the two-person rule and a refused role (2:10 to 3:00)

**On screen:** click Messages. Six drafts are waiting, each showing who must approve it. Use the "Your name" box and the "Acting as" list, then the buttons on each message.

| Do | Message | Name | Acting as | The page says |
|---|---|---|---|---|
| Approve | Berth and cargo request | Dr Bright | Master | "Master cannot approve this. It needs Duty ops manager or Head of network ops." |
| Approve | Voyage instruction | Dr Bright | Duty ops manager | "Approved by Dr Bright (Duty ops manager); still needs CSO" |
| Approve | Voyage instruction | Dr Bright | CSO | "Dr Bright (Duty ops manager) has already approved this. The second approval must come from a different person." |
| Approve | Voyage instruction | justkiki | CSO | "Approved by Dr Bright (Duty ops manager) and justkiki (CSO)" |

**Say:** "The agent drafts and people decide. The voyage instruction needs the duty operations manager and the CSO, and they must be two different people, so Dr Bright can't approve it twice by switching role. A role that can't approve a message is refused with the reason. Every action goes into a log where each row carries the hash of the row before, so a changed or deleted row shows up as a broken chain."

If there is time, also try Dr Bright as Head of network ops on the voyage instruction: "Head of network ops is the backup for this message and can approve from 2026-03-02 01:59 UTC."

### 6. Release to the outbox (3:00 to 3:20)

**On screen:** on the voyage instruction, click "Release to outbox". Then, in terminal 3, run `ls service/outbox/*/`.

**Point at:** "Approved by Dr Bright (Duty ops manager) and justkiki (CSO), then released to the outbox folder. Nothing was sent." The terminal lists `master.json`, `master.txt` and `master_inmarsat_c.txt`. The badge reads "Log chain verified".

**Say:** "Only a fully approved message can be released, and release means a file in a folder: the MVP never emails or calls anything. The short Inmarsat-C version is there in case the ship's VSAT link is down."

Optional, 5 seconds: type `Captain`, act as Master, click "Master accepts": "Released. Captain (Master) accepted it". The master keeps the final say.

### 7. JWLA-033 issues a fresh card (3:20 to 3:55)

**On screen:** in terminal 3, run the `echo` command from the setup. Go back to tab A. The monitor issues version 2 within 10 seconds and the page picks it up within another 15, so talk through the wait.

**Point at:** the red banner "Card superseded by version 2: ... Look-ahead: uses ports listed after the decision time. Approvals lapsed.", the banner "Look-ahead: this card uses JWLA-033, published 3 March 2026, after the decision time. It illustrates a fresh card only and is never a replay input.", the chip "Card HMZ-EB48A87D, version 2", the recommendation "No option passes the gates: hold position and escalate to the CSO and master.", the voyage instruction back to "Awaiting Duty ops manager or Head of network ops + CSO", and the log's top row "card superseded; approvals lapse".

**Say (while waiting):** "On 3 March the Joint War Committee extended the listed area to Oman, which takes in Salalah and Duqm. That is after our decision time, so it is look-ahead and never a replay input; we use it only to show what happens when the world changes. The monitor sees the new fact and issues a fresh card version. No approval carries over to it: every message starts again. With Oman listed, a long hold has no refuel stop in reach and every port is either listed or hasn't confirmed reefer plugs, so nothing passes the gates and the card escalates to the CSO and the master."

### 8. The score against carriers (3:55 to 4:20)

**On screen:** switch to tab B (the public page, still on the worked example) and click Replay score. Tab A now shows the fresh card, which has no pick, so its score would show only one step.

**Point at:** Step 1, Hold, "Yes: AK09, AK13, AK18", 3 of 8; Step 2, Divert, "Yes: AK11, AK12, AK14, AK17", 4 of 8.

**Say:** "We scored the plan against the eight carrier actions in the answer key, which the card never sees. Both steps match what carriers did. We are careful with that: a two-step plan gets two chances to match, no carrier row names Salalah, and six of the eight rows are grade C ship tracking or trade press. Under the strictest reading one row drops out, and both steps still match."

### 9. Close (4:20 to 4:40)

**On screen:** tab A or B, top of the page.

**Say:** "One formula module drives the page, the service and the tests, so the numbers can't drift. It runs on free tiers with no language model, every number has a source and a date or says assumed, and nothing leaves without a named person's approval, two for the voyage instruction. The next fixes are a real trucking quote from Salalah to Jebel Ali, a confirmed list of alternate ports, and the live watcher. The link and the code are in the README."

## If something goes wrong

- **The local service will not start.** Run the whole demo on tab B. Approvals, the refused role and the two-person rule work the same way, with the chip "Demo mode: the log is kept in this browser only". There is no "Release to outbox" button on the public page, so say that the outbox step needs the local service. For step 7, tick "Fresh card: JWLA-033 lists Oman (3 Mar, after the decision time)" under Inputs, in the Switches box: the page issues a new card version, shows the look-ahead banner and lapses the approvals.
- **The fresh card does not appear within 30 seconds.** Check terminal 2 for the monitor's message, then reload tab A.
- **Running long.** Skip the optional backup-approver and master-accept clicks, and show only the 150 t case in step 4. If it is still long, show only the recommendation box in step 3.

After the demo, reset with the commands in "Before you start", step 1.

## Video

Our brief and files do not ask for a video, so recording one is optional. If the hackathon does ask for one, record this script as it stands with any screen recorder, at the same zoom, and keep it under 5 minutes.
