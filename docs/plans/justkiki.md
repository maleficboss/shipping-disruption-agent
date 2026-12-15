# justkiki's build plan (10%): proof that the card is right

You own the checks: one test per edge case the brief lists, the evaluation of the recommendation against what carriers actually did, and a parity check that the design doc's numbers match what the model computes. About 5 hours from Wednesday to Friday, plus a click-through of the live page. Everything lives in `eval/`.

Read `docs/TEAM_PLAN.md` (the schedule) and `AGENTS.md` (the rules) first. Background: the design doc's sections D10 (Edge cases), D11 (Evaluation against what carriers did) and D12 (Worked example) in `docs/design_doc.md`.

## Why your part matters

The brief rejects the project if the replay isn't compared with what carriers actually did, or if the demo's numbers don't match the doc's formulas. It also lists eleven edge cases the design must handle. Your tests are the evidence for all three, and the README will quote your results.

## How to work with your agent

1. Accept Usman's GitHub invite, then set up once (Git Bash on Windows):
   ```sh
   git config --global user.name "Your Name"
   git config --global user.email "ID+username@users.noreply.github.com"   # GitHub, Settings, Emails, private address
   git clone https://github.com/maleficboss/shipping-disruption-agent.git
   cd shipping-disruption-agent
   sh scripts/setup.sh            # turns on the hooks; should say "7 tests passed"
   ```
2. Open the repo folder in your coding agent and paste the prompt from `AGENT_PROMPT.md` in your zip.
3. One step at a time ("Do step K1"). Check the result yourself before you tell it to commit and push.
4. If your agent can't open the folder (a plain chat window), upload `AGENTS.md`, this plan, `model/card_model.js` and the files the step names, then copy its code into `eval/` yourself and commit under your own name.

You only need Node 18 or later for your tests. They are plain `.mjs` files using `node:assert/strict`, no packages, and each must exit non-zero when a check fails. `sh scripts/test_all.sh` runs every `eval/*.test.mjs` file automatically.

## The steps

**K1. Edge-case tests (Wednesday, about 2 h)**

`eval/edge_cases.test.mjs`: import `computeCard` from `../model/card_model.js` and test each case below. The expected results were checked against model 1.0.1 on 15 Dec 2026. If a result differs, don't change the expectation to match: tell Usman, because it means the model or the doc is wrong.

| Edge case (brief) | Inputs | Expected |
|---|---|---|
| Worked example | none (defaults) | Two steps: hold, then divert; pick "Divert to Salalah"; plan total 7,116,807; plan fuel need 90.9 t, margin 372.1 t |
| No safe port nearby | `rob_t: 150` | `pick` is null; one step whose text starts "No option passes the gates"; `plan_total_usd` is null |
| No fuel at the nearest port | `bunker_unavailable_ports: ["Duqm"]` | The hold option's refuel stop moves from Duqm (detour 484 nm) to Salalah (detour 998 nm); the pick stays Salalah |
| Ship trapped inside (approach) | `position: "P1"` | Step 1 holds at H1 (text contains "Hold at H1"); pick Salalah; plan total 7,718,128 |
| Alternate port full | `salalah_full: true` | Pick is "Hold position until the strait reopens"; its refuel stop is Duqm |
| Reefer cargo | `reefer_confirmed_ports: ["Duqm"]` | Pick becomes "Divert to Duqm", total 5,498,548 (Duqm is blocked by default only because its reefer plugs are unconfirmed) |
| Flag and ownership risk, seizure | `links_us_uk_il: true` | High-rate war block rises from 350,000 to 525,000 (x1.5); the Khor Fakkan, Fujairah and Sohar diverts become Critical; the pick stays Salalah |
| A Critical option is never picked | every position (P1, P2, H1) with and without links | No option with `risk.tier` "Critical" has `recommendable` true |
| GPS jamming | `position_error_nm` 0, 20, 40 | Plan fuel need 88.2, 90.9, 93.6 t: a bigger buffer always needs more fuel |
| Situation changes mid-diversion (look-ahead) | `extra_listed_ports: ["Sohar","Duqm","Salalah"]` | No pick; escalate. With `cso_accepts_high_risk: true` as well: Salalah, total 7,466,807 |
| CSO sign-off plus confirmed plugs | `cso_accepts_high_risk: true, reefer_confirmed_ports: ["Khor Fakkan"]` | Pick "Divert to Khor Fakkan", total 2,487,578 |
| Port confirms before the hold ends | `port_confirmed: true` | One step only: divert to Salalah, total 6,813,931 |
| Faster speed | `speed_kn: 18` | Plan total 7,084,342 (the doc's figure) |
| Inputs are not changed by the model | any | `DEFAULTS` is identical before and after `computeCard` |

Two cases in the brief can't be a model test: "no approval before the deadline" (Usman's server and page handle it) and "the ship loses its internet link" (the design answers it with the Inmarsat-C short form, which Usman's draft tests cover). List both at the end of the test output as "covered elsewhere".

Commit: `eval: edge-case tests for every case in design doc D10`

**K2. The answer key matches the model (Thursday, about 0.5 h)**

`eval/answer_key.test.mjs`: read `data/context/answer_key.csv` (a small CSV parser is fine; fields can contain commas inside quotes). Keep rows whose `use` column is exactly "scoring only". Checked on 15 Dec: that is eight rows, AK08, AK09, AK11, AK12, AK13, AK14, AK17 and AK18. Check that their IDs and `card_option` values match `ANSWER_KEY_SCORED` in the model one for one, and that no row marked "not scored" or "input ..." is in the model's list.

Commit: `eval: check the model's answer key against answer_key.csv`

**K3. Evaluation report (Thursday, about 1 h)**

`eval/evaluate.mjs` (a script, not a test): compute the card with default inputs, score its steps with `scoreReplay`, and write `eval/report.json` (shape in `docs/INTERFACES.md` section 7) and `eval/report.md`, a short page Usman can paste into the README:

- the split of the eight scored rows by option (hold 3, divert 4, turn back 1);
- each step and the rows it matches (step 1 hold: AK09, AK13, AK18, 3 of 8; step 2 divert: AK11, AK12, AK14, AK17, 4 of 8);
- the doc's three cautions in plain words: a two-step plan gets two chances, so each step is scored on its own; no scored row names Salalah; and the answer key is a record of what carriers did, not proof that it was right.

Run it, check the numbers by hand against design doc D11, and commit both outputs: `eval: evaluation against carrier actions, report.md and report.json`

**K4. Parity between the doc and the model (Friday, about 1 h)**

`eval/parity.test.mjs`:

- The numbers the design doc quotes for the worked example appear in `docs/design_doc.md` and equal what the model computes: plan total 7,116,807; hold step 302,876; divert step 6,813,931; plan fuel need 90.9 t and margin 372.1 t; break-even 45.0 days; the 18-knot plan 7,084,342; plan leg 84.9 t. Format the model's numbers the way the doc writes them (thousands separators, one decimal for tonnes) and search the doc text.
- `model/MODEL_SHA256.txt` matches the SHA-256 of `model/card_model.js` (use `node:crypto`).
- Once Dr Bright's `data/out/ports.json` exists: every port in it exists in the model's `PORTS`, and `listed_on_decision_date` equals the model's `listed`. Until the file exists, print "ports parity skipped: data/out/ports.json not there yet" and pass; from Friday it must be there.

Commit: `eval: doc and model parity checks`

**K5. Click-through of the live page (Friday afternoon, about 0.5 h)**

Before the 18:00 freeze, open the live page (Usman will post the link) on a computer and a phone and check: both green chips at the top; the recommendation says hold up to 48 h then Salalah, USD 7,116,807; changing fuel on board to 150 t shows "No option passes the gates"; the JWLA-033 switch shows the look-ahead banner and issues a new card; approving the voyage instruction with the wrong role is refused; an edit resets approvals; the print preview is readable. Write anything wrong as rows in `docs/CHANGE_REQUESTS.md` (to: Usman) and post a one-line summary in the group chat.

On Saturday, play an approver during the rehearsal.

## Done means

- `sh scripts/test_all.sh` passes with your three test files in it.
- `eval/report.md` and `eval/report.json` are committed and match design doc D11.
- Every commit is authored by you, with no AI co-author or "Generated with" lines.
