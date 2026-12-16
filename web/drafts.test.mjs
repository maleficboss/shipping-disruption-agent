// drafts.test.mjs: the messages carry only the card's numbers, and the approval rules hold.
// Run: node web/drafts.test.mjs   (Node 18 or later; no packages needed)
import assert from "node:assert/strict";
import { computeCardSafe } from "../model/card_guard.js";
import { DEFAULTS } from "../model/card_model.js";
import { cardIdOf, drafts, fmt, missedDeadlineText, msgStatus, refusal, SHORT_LIMIT, shortInstruction, stateFrom, t1 } from "./drafts.js";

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

test("the missed-deadline text calls the position safe only outside listed waters", () => {
  const text = (position) => { const p = { ...DEFAULTS, position }; return missedDeadlineText(computeCardSafe(p), p); };
  assert.match(text("P2"), /deadline \(2026-03-02 05:59 UTC\): nothing was sent to the ship\. The ship keeps its safe position outside listed waters/);
  assert.match(text("P1"), /inside listed waters, so the master decides/);
  assert.match(text(null), /outside the route table, so the master decides/);
});

test("a ship outside the route table gets no messages", () => assert.deepEqual(make({ position: null }).list, []));

// The approval rules. tell() records an action the way the log does, or throws the reason it was refused.
const START = "2026-03-01 23:59 UTC", BACKUP = "2026-03-02 01:59 UTC", DEADLINE = "2026-03-02 05:59 UTC";
const desk = (m) => {
  const rows = [];
  const tell = (approver, role, decision, extra = {}, now = START) => {
    const st = stateFrom(rows), a = { approver, role, decision, draft_text: st.text ?? m.body, ...extra };
    const no = refusal(m, st, a, now);
    if (no) throw new Error(no);
    rows.push(a);
  };
  return { tell, state: () => stateFrom(rows), status: () => msgStatus(m, stateFrom(rows)) };
};

test("two keys: the voyage instruction needs two roles and two different people", () => {
  const d = desk(get({}, "master"));
  d.tell("Ada", "Duty ops manager", "approve");
  assert.match(d.status()[1], /still needs CSO$/);
  assert.throws(() => d.tell(" ada ", "CSO", "approve"), /must come from a different person/);
  assert.throws(() => d.tell("Ben", "Duty ops manager", "approve"), /Already approved by Ada/);
  d.tell("Ben", "CSO", "approve");
  assert.equal(d.status()[0], "approved");
});

test("no name, an unknown role or a role that isn't needed is refused", () => {
  const d = desk(get({}, "master"));
  for (const name of ["", "  ", undefined, null]) assert.throws(() => d.tell(name, "CSO", "approve"), /needs a named person/);
  assert.throws(() => d.tell("Ada", "Cook", "approve"), /Unknown role/);
  assert.throws(() => d.tell("Ada", "Commercial or legal", "approve"), /cannot approve this/);
});

test("a refused approval changes nothing, so a rejection stays", () => {
  const d = desk(get({}, "master"));
  d.tell("Ben", "CSO", "reject");
  assert.throws(() => d.tell("Cy", "Commercial or legal", "approve"));
  assert.deepEqual(d.status(), ["rejected", "Rejected by Ben (CSO)"]);
  d.tell("Ada", "Duty ops manager", "approve"); // someone allowed to approve can start again
  assert.equal(d.state().rejected, null);
});

test("an edit clears earlier approvals, and the old text can no longer be approved", () => {
  const m = get({}, "master"), d = desk(m);
  d.tell("Ben", "CSO", "approve");
  d.tell("Ada", "Duty ops manager", "edit", { edit_text: "new text" });
  assert.deepEqual(d.state(), { by: [], rejected: null, text: "new text", sent: false, master: null });
  assert.throws(() => d.tell("Ben", "CSO", "approve", { draft_text: m.body }), /text has changed/);
  assert.throws(() => d.tell("Ben", "CSO", "edit", { edit_text: " " }), /can't be empty/);
});

test("a backup approves only after 2 hours, and nobody approves from the deadline on", () => {
  for (const [key, role] of [["master", "Head of network ops"], ["port", "Head of network ops"], ["ins", "Duty ops manager"]]) {
    const d = desk(get({}, key));
    assert.throws(() => d.tell("Dee", role, "approve"), /can approve from 2026-03-02 01:59 UTC/, key);
    assert.throws(() => d.tell("Dee", role, "approve", {}, DEADLINE), /deadline/, key);
    d.tell("Dee", role, "approve", {}, BACKUP);
  }
});

console.log(`${passed} checks passed`);
