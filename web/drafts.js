// drafts.js: the messages a card leads to, who must approve each one, and what approving, editing or rejecting does.
// Plain templates filled with the card's numbers: no language model, and no number that isn't the model's.
// The page and the approval service both use this file, so the text and the roles are written once.
import { DEFAULTS, POSITIONS } from "../model/card_model.js";

export const fmt = (x, d = 0) => Number(x).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
export const neg = (x) => (x < 0 ? "−" : "");
export const usd = (x) => neg(x) + "USD " + fmt(Math.abs(x));
export const t1 = (x) => neg(x) + fmt(Math.abs(x), 1);

// ---------- card ID (INTERFACES section 5) ----------
export const canonical = (inputs = {}) => JSON.stringify({ ...DEFAULTS, ...inputs });
function fnv(s) { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h.toString(16).padStart(8, "0"); }
export const cardIdOf = (inputs) => "HMZ-" + fnv(canonical(inputs)).toUpperCase();

// ---------- messages ----------
const OPS = ["Duty ops manager", "Head of network ops"];
const LEAVES_ROUTE = ["divert", "reroute", "turn_back"];
const reserveText = (pf, p) => `${t1(Math.abs(pf.margin_t))} t ${pf.margin_t < 0 ? "short of keeping" : "above"} the ${fmt(p.reserve_t)} t reserve`;
const pickOf = (card) => card.options.find((o) => o.label === card.pick) || null;

// card: what computeCardSafe returned, plus its id. p: the full inputs behind it.
// needs: one person from each group must approve. A card with no options (ship outside the route table) has no messages.
export function drafts(card, p) {
  if (!card.options.length) return [];
  const pick = pickOf(card), id = card.id, tl = card.timeline, pf = card.plan_fuel;
  const steps = card.steps.map((s) => `Step ${s.step}: ${s.text}.`).join("\n   ");
  const boxes = p.n20 + p.n40 + p.nReefer;
  const sit = "JMIC Update 001 (grade A, 1 Mar 2026) raises the regional threat to CRITICAL after attacks on merchant ships in the Gulf of Oman, the Musandam approaches and UAE waters. Iran reportedly bans Hormuz transit (JMIC Advisory Note 001-26, 28 Feb). Steamship Mutual L.478: Gulf war cover cancelled 72 h after 00:00 GMT 1 Mar.";
  const out = [];
  const listedPick = pick && pick.risk.tier === "High";
  out.push({ key: "master", title: "Voyage instruction", to: "Master, MV Scenario Express", channel: "Email over VSAT; Inmarsat-C text if VSAT is down",
    needs: [OPS, ["CSO"]], backup: `Head of network ops from ${tl.backup_approver_after}`, short: shortInstruction(card, p),
    body: `CARD ${id}   ISSUED ${tl.card_issued}\n1. SITUATION: ${sit}\n2. INSTRUCTION:\n   ${pick ? steps : "Hold position outside listed waters. No option passes the safety, fuel and port checks; the CSO and the master will be consulted and a further instruction follows."}\n3. ${listedPick ? `Entry to listed waters for ${pick.dest} is approved by the CSO. Report before entering.` : "Do not enter waters west of the line Ras al Hadd to the Iran-Pakistan border (JWLA-032 listed area) without a further approved instruction."}\n4. FUEL: ${pf ? `plan need ${t1(pf.need_t)} t, ${reserveText(pf, p)}${pf.refuel ? `; refuel at ${pf.refuel} before the reserve is reached` : ""}` : "confirm fuel on board now"}. Chief engineer to confirm fuel on board in the next noon report.\n5. Expect GNSS and AIS interference (UKMTO Advisory 003-26). Report position by Inmarsat-C if VSAT fails.\n6. Nothing in this instruction limits the master's authority under SOLAS V/34-1.\nAcknowledge receipt.` });
  if (pick && LEAVES_ROUTE.includes(pick.option)) {
    out.push({ key: "port", title: "Berth and cargo request", to: `${pick.dest} port agent`, channel: "DCSA Port Call where accepted, else email; pre-arrival data through the national Maritime Single Window", needs: [OPS], backup: "Head of network ops",
      body: `CARD ${id}\nMV Scenario Express, 6,500 TEU, draught 14.0 m, Liberia flag.\nRequest an unplanned call at ${pick.dest}. ETA about ${tl.eta_pick}.\nCargo to discharge: ${fmt(boxes)} boxes (${fmt(p.n20)} x 20 ft, ${fmt(p.n40)} x 40 ft dry, ${fmt(p.nReefer)} x 40 ft reefer), ${fmt(card.derived.teu)} TEU.\nReefer plugs needed: ${fmt(p.nReefer)}. Dangerous goods: ${fmt(p.nDG)} boxes, ${fmt(p.nDG - p.nDGclass1)} of IMDG classes 3, 8 and 9 and ${fmt(p.nDGclass1)} of class 1.4S.\nPlease confirm berth window, reefer plugs, DG acceptance, yard space and bunker availability${tl.hold_until ? ` by ${tl.hold_until}` : ""}.` });
  }
  out.push({ key: "ja", title: pick && LEAVES_ROUTE.includes(pick.option) ? "Call cancellation" : "Delay notice", to: "Jebel Ali terminal and agent", channel: "DCSA Port Call or email", needs: [OPS], backup: "Head of network ops",
    body: `CARD ${id}\nMV Scenario Express, original ETA Jebel Ali ${tl.original_eta_jebel_ali}.\n${pick && LEAVES_ROUTE.includes(pick.option) ? `The call is cancelled. Cargo will be discharged at ${pick.dest}${p.eov_invoked ? " under End of Voyage" : ""} and moved on by road.` : `The ship is holding outside the listed area until the strait reopens (planning horizon ${fmt(p.closure_days)} days). New ETA to follow.`}` });
  const eov = pick && LEAVES_ROUTE.includes(pick.option) && p.eov_invoked;
  const L = pick ? pick.cost.lines : {};
  out.push({ key: "cargo", title: eov ? "End of Voyage notice" : "Delay notice", to: "Cargo owners and forwarders on this sailing", channel: "Email and customer portal; DCSA Track & Trace event where subscribed",
    needs: eov ? [OPS, ["Commercial or legal"]] : [OPS], backup: "Head of network ops",
    body: eov ? `CARD ${id}\nUnder the war clause of the bill of lading, the voyage of MV Scenario Express will end at ${pick.dest}. Cargo will be available there from about ${tl.eta_pick}.\nOnward transport, storage and handling are for the cargo's account. Estimates for the whole sailing (assumed rates): ${L.trucking ? `trucking ${usd(L.trucking.usd)}, ` : ""}${L.handling ? `handling ${usd(L.handling.usd)}, ` : ""}storage ${usd((L.storage || { usd: 0 }).usd)}, reefer power ${usd((L.reefer_power || { usd: 0 }).usd)}${L.relay ? `, relay ${usd(L.relay.usd)}` : ""}.\nReefer and DG cargo owners: please confirm onward arrangements by ${tl.decision_deadline}.` :
      `CARD ${id}\nMV Scenario Express is ${pick && pick.option === "hold" ? `holding outside the listed area until the strait reopens (planning horizon ${fmt(p.closure_days)} days)` : pick ? `proceeding as follows: ${pick.label}` : "holding outside the listed area while options are reviewed"}. We will update you within 24 hours.` });
  out.push({ key: "ins", title: "Route change notice", to: "War-risk underwriters and P&I club, via broker", channel: "Email", needs: [["CSO", "Duty ops manager"]], backup: "Duty ops manager",
    body: `CARD ${id}\nMV Scenario Express, Liberia flag, no US, UK or Israeli links${p.links_us_uk_il ? " (CORRECTION: links reported; see card)" : ""}. Position ${POSITIONS[p.position].label} at ${tl.card_issued}.\nPlan: ${card.steps.map((s) => s.text).join("; then ")}.\n${pick && pick.cost.war_risk.blocks ? `The plan enters JWC-listed waters: please quote additional premium for ${pick.cost.war_risk.blocks} x 7 days.` : "The plan stays outside JWC-listed waters until the strait reopens."}` });
  out.push({ key: "ukmto", title: "Position report (the master sends)", to: "UKMTO", channel: "Master's own report", needs: [["Master"]], backup: "None: the master sends",
    body: `CARD ${id}\nMV Scenario Express. Position ${POSITIONS[p.position].label} at ${tl.card_issued}. ${pick ? `Intention: ${card.steps.map((s) => s.text).join("; then ")}.` : "Holding outside the listed area."} Speed ${p.speed_kn} kn.` });
  return out;
}

// The voyage instruction for Inmarsat-C, used if VSAT is down: plain ASCII and short, because the link is slow and text only.
export const SHORT_LIMIT = 600; // characters; assumed, not an Inmarsat figure
export function shortInstruction(card, p) {
  const pick = pickOf(card), pf = card.plan_fuel;
  return [
    `CARD ${card.id} ISSUED ${card.timeline.card_issued}`,
    "TO MASTER MV SCENARIO EXPRESS",
    ...card.steps.map((s) => `${s.step}. ${s.text}.`),
    pick && pick.risk.tier === "High" ? `CSO approves entry to listed waters for ${pick.dest}. Report before entering.`
      : "Do not go west of the line Ras al Hadd to Iran-Pakistan border without a further approved instruction.",
    pf ? `Fuel need ${t1(pf.need_t)} t, ${reserveText(pf, p)}.${pf.refuel ? ` Refuel at ${pf.refuel}.` : ""}` : "Confirm fuel on board now.",
    "Expect GNSS and AIS interference. Report position by Inmarsat-C.",
    "Master's authority under SOLAS V/34-1 is not limited. Acknowledge.",
  ].join("\n");
}

// ---------- approval rules ----------
export const needsText = (m) => m.needs.map((g) => g.join(" or ")).join(" + ");
const missing = (m, st) => m.needs.filter((g) => !g.some((r) => st.by.includes(r)));
export const newState = () => ({ by: [], rejected: null, text: null });

// Returns { st } with the message's new state, or { refused } with the reason and no change at all.
export function decide(m, st, role, action, text = null) {
  if (action === "approve") {
    if (!m.needs.some((g) => g.includes(role))) return { refused: `${role} cannot approve this. It needs ${needsText(m)}.` };
    return { st: { ...st, rejected: null, by: st.by.includes(role) ? st.by : [...st.by, role] } };
  }
  if (action === "edit") return { st: { ...st, text, by: [] } };
  if (action === "reject") return { st: { ...st, rejected: role, by: [] } };
  return { refused: `Unknown action: ${action}.` };
}

export function msgStatus(m, st) {
  if (st.rejected) return ["rejected", `Rejected by ${st.rejected}`];
  const left = missing(m, st);
  if (!left.length) return ["approved", `Approved by ${st.by.join(" and ")}. Logged; nothing is sent from this demo.`];
  if (st.by.length) return ["", `Approved by ${st.by.join(", ")}; still needs ${left.map((g) => g.join(" or ")).join(" + ")}`];
  return ["", `Awaiting ${needsText(m)}`];
}
