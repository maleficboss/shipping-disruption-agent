// drafts.test.mjs: the messages carry only the card's numbers, and the approval rules hold.
// Run: node web/drafts.test.mjs   (Node 18 or later; no packages needed)
import assert from "node:assert/strict";
import { computeCardSafe } from "../model/card_guard.js";
import { DEFAULTS } from "../model/card_model.js";
import { cardIdOf, decide, drafts, fmt, msgStatus, newState, SHORT_LIMIT, shortInstruction, t1 } from "./drafts.js";

let passed = 0;
const test = (name, fn) => { fn(); passed += 1; console.log("ok  " + name); };

// The page's presets, plus a fuel-limited hold and a hold as the pick.
const CASES = {
  "worked example": {}, "18 knots": { speed_kn: 18 }, "Duqm plugs": { reefer_confirmed_ports: ["Duqm"] },
  "Khor Fakkan with sign-off": { cso_accepts_high_risk: true, reefer_confirmed_ports: ["Khor Fakkan"] },
  "Salalah full": { salalah_full: true }, "linked ship": { links_us_uk_il: true }, "inside listed waters": { position: "P1" },
  "closure 30 days": { closure_days: 30 }, "150 t": { rob_t: 150 }, "Duqm no fuel": { bunker_unavailable_ports: ["Duqm"] },
  "JWLA-033": { extra_listed_ports: ["Sohar", "Duqm", "Salalah"] }, "port confirmed": { port_confirmed: true }, "240 t": { rob_t: 240 },
};
const make = (inputs) => {
  const p = { ...DEFAULTS, ...inputs };
  const card = { ...computeCardSafe(p), id: cardIdOf(p) };
  return { p, card, list: drafts(card, p) };
};
const each = (fn) => { for (const [name, inputs] of Object.entries(CASES)) fn(make(inputs), name); };
const get = (inputs, key) => make(inputs).list.find((m) => m.key === key);

test("the worked example's card ID is HMZ-FA7D2F0F", () => assert.equal(cardIdOf({}), "HMZ-FA7D2F0F"));

test("every draft starts with the card ID", () => each(({ card, list }, name) => {
  assert.ok(list.length >= 5, name);
  for (const m of list) assert.ok(m.body.startsWith(`CARD ${card.id}`), `${name}: ${m.key}`);
}));

test("every number in the voyage instruction, long and short, is in the card", () => each(({ p, card, list }, name) => {
  const inCard = new Set(JSON.stringify(card).match(/\d+(?:\.\d+)?/g));
  const walk = (x) => { if (typeof x === "number") { inCard.add(fmt(Math.abs(x))); inCard.add(t1(Math.abs(x))); } else if (x && typeof x === "object") Object.values(x).forEach(walk); };
  walk(card);
  const references = new Set(["032", "34", "1", "2", "3", "4", "5", "6"]); // JWLA-032, SOLAS V/34-1 and the paragraph numbers
  const m = list[0];
  for (const text of [m.body, m.short]) for (const n of text.replace(card.id, "").match(/\d[\d,]*(?:\.\d+)?/g)) assert.ok(inCard.has(n.replace(/,$/, "")) || references.has(n), `${name}: ${n}`);
  if (card.plan_fuel) for (const x of [t1(card.plan_fuel.need_t), t1(Math.abs(card.plan_fuel.margin_t)), fmt(p.reserve_t)]) { assert.ok(m.body.includes(x + " t"), `${name}: ${x}`); assert.ok(m.short.includes(x + " t"), `${name}: short ${x}`); }
  if (card.pick) for (const s of card.steps) { assert.ok(m.body.includes(s.text)); assert.ok(m.short.includes(s.text)); }
}));

test("a plan that needs a refuel says the fuel is short, not 'above' by a negative amount", () => {
  const m = get({ salalah_full: true }, "master");
  assert.match(m.body, /242\.6 t short of keeping the 137 t reserve; refuel at Duqm/);
  assert.match(m.short, /242\.6 t short of keeping the 137 t reserve\. Refuel at Duqm\./);
});

test(`the Inmarsat-C version is plain ASCII and under ${SHORT_LIMIT} characters`, () => each(({ p, card }, name) => {
  const s = shortInstruction(card, p);
  assert.ok(s.length < SHORT_LIMIT, `${name}: ${s.length}`);
  assert.match(s, /^[\n\x20-\x7e]+$/, name);
}));

test("the voyage instruction always needs the CSO and the duty ops manager or head of network ops", () => each(({ list }, name) =>
  assert.deepEqual(list[0].needs, [["Duty ops manager", "Head of network ops"], ["CSO"]], name)));

test("the port request counts the class 1.4S boxes apart from classes 3, 8 and 9", () =>
  assert.match(get({}, "port").body, /Dangerous goods: 40 boxes, 36 of IMDG classes 3, 8 and 9 and 4 of class 1\.4S\./));

test("the Jebel Ali message is titled a cancellation only when its text cancels the call", () => each(({ list }, name) => {
  const m = list.find((x) => x.key === "ja");
  assert.equal(m.title === "Call cancellation", m.body.includes("The call is cancelled"), name);
}));

test("a ship outside the route table gets no messages", () => assert.deepEqual(make({ position: null }).list, []));

test("two keys: one approval does not release the voyage instruction", () => {
  const m = get({}, "master");
  let { st } = decide(m, newState(), "Duty ops manager", "approve");
  assert.match(msgStatus(m, st)[1], /still needs CSO$/);
  ({ st } = decide(m, st, "CSO", "approve"));
  assert.equal(msgStatus(m, st)[0], "approved");
});

test("a refused approval changes nothing, so a rejection stays", () => {
  const m = get({}, "master");
  const { st } = decide(m, newState(), "CSO", "reject");
  const r = decide(m, st, "Commercial or legal", "approve");
  assert.match(r.refused, /^Commercial or legal cannot approve this/);
  assert.equal(r.st, undefined);
  assert.deepEqual(msgStatus(m, st), ["rejected", "Rejected by CSO"]);
  assert.equal(decide(m, st, "CSO", "approve").st.rejected, null); // someone allowed to approve can start again
});

test("an edit clears earlier approvals", () => {
  const m = get({}, "master");
  const a = decide(m, newState(), "CSO", "approve").st;
  const e = decide(m, a, "Duty ops manager", "edit", "new text").st;
  assert.deepEqual(e, { by: [], rejected: null, text: "new text" });
});

console.log(`${passed} checks passed`);
