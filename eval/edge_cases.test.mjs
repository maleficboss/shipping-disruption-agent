// edge_cases.test.mjs: one check per edge case in design doc D10, run against model/card_model.js
// and, for a ship outside the model's route table, model/card_guard.js.
// Run: node eval/edge_cases.test.mjs   (Node 18 or later; no packages needed)
// The expected values were checked against model 1.0.1 on 15 Dec 2026. If a check fails, do not change
// the expected value to make it pass: the model or the doc is wrong, so raise it in docs/CHANGE_REQUESTS.md.
import assert from "node:assert/strict";
import { computeCardSafe } from "../model/card_guard.js";
import { computeCard, DEFAULTS, MODEL_VERSION } from "../model/card_model.js";

const defaultsAtStart = JSON.stringify(DEFAULTS);

// Every check runs even if an earlier one fails, so one run shows everything that is wrong.
let passed = 0;
const failures = [];
const test = (name, fn) => {
  try { fn(); passed += 1; console.log("ok    " + name); }
  catch (err) { failures.push(name); console.error("FAIL  " + name + "\n      " + err.message.replace(/\n/g, "\n      ")); }
};

// Look up one option on the card by its label, for example "Divert to Duqm".
const option = (card, label) => {
  const found = card.options.find((o) => o.label === label);
  assert.ok(found, `the card has no option called "${label}"`);
  return found;
};
const HOLD = "Hold position until the strait reopens";
const check = (opt, start) => {
  const found = opt.checks.find((c) => c.name.startsWith(start));
  assert.ok(found, `"${opt.label}" has no port check starting "${start}"`);
  return found;
};

console.log(`Edge cases, design doc D10, model ${MODEL_VERSION}`);

test("worked example: hold, then divert to Salalah, USD 7,116,807", () => {
  const c = computeCard();
  assert.deepEqual(c.steps.map((s) => s.option), ["hold", "divert"]);
  assert.equal(c.pick, "Divert to Salalah");
  assert.equal(c.plan_total_usd, 7116807);
  assert.equal(c.plan_fuel.need_t, 90.9);
  assert.equal(c.plan_fuel.margin_t, 372.1);
});

test("no safe port nearby (150 t on board): no pick, hold and escalate", () => {
  const c = computeCard({ rob_t: 150 });
  assert.equal(c.pick, null);
  assert.equal(c.steps.length, 1);
  assert.match(c.steps[0].text, /^No option passes the gates/);
  assert.equal(c.plan_total_usd, null);
});

test("no fuel at the nearest port: the hold refuels at Salalah instead of Duqm", () => {
  const before = option(computeCard(), HOLD).fuel.refuel;
  assert.equal(before.port, "Duqm");
  assert.equal(before.detour_nm, 484);
  const c = computeCard({ bunker_unavailable_ports: ["Duqm"] });
  const after = option(c, HOLD).fuel.refuel;
  assert.equal(after.port, "Salalah");
  assert.equal(after.detour_nm, 998);
  assert.equal(c.pick, "Divert to Salalah");
});

test("ship trapped inside, on the approach (P1): holds at H1, then Salalah, USD 7,718,128", () => {
  const c = computeCard({ position: "P1" });
  assert.equal(c.steps[0].option, "hold");
  assert.match(c.steps[0].text, /Hold at H1/);
  assert.equal(c.pick, "Divert to Salalah");
  assert.equal(c.plan_total_usd, 7718128);
});

test("ship trapped inside, west of Hormuz (G1) or position unknown: no pick, escalate, no crash", () => {
  for (const position of ["G1", null]) {
    const c = computeCardSafe({ position });
    assert.equal(c.pick, null);
    assert.equal(c.plan_total_usd, null);
    assert.deepEqual(c.options, []);
    assert.deepEqual(c.steps.map((s) => s.option), ["escalate"]);
    assert.match(c.steps[0].text, /duty ops manager and the CSO must decide/);
  }
  // Positions the model does know must come back exactly as the model computes them.
  for (const position of ["P1", "P2", "H1"]) assert.deepEqual(computeCardSafe({ position }), computeCard({ position }));
});

test("alternate port full (Salalah): hold until the strait reopens, refuel at Duqm", () => {
  const c = computeCard({ salalah_full: true });
  assert.equal(c.pick, HOLD);
  assert.equal(c.plan_fuel.refuel, "Duqm");
  assert.equal(option(c, HOLD).fuel.refuel.port, "Duqm");
});

test("reefer cargo: plugs confirmed at Duqm make it the pick, USD 5,498,548", () => {
  const blockedBy = option(computeCard(), "Divert to Duqm").blocked_by;
  assert.equal(blockedBy.length, 1, "Duqm should be blocked by its reefer plugs and nothing else");
  assert.match(blockedBy[0], /^Reefer plugs/);
  const c = computeCard({ reefer_confirmed_ports: ["Duqm"] });
  assert.equal(c.pick, "Divert to Duqm");
  assert.equal(c.plan_total_usd, 5498548);
});

test("reefer cargo: a delay over the 21-day limit is flagged", () => {
  const c = computeCard();
  assert.equal(DEFAULTS.reefer_max_delay_days, 21);
  const hold = option(c, HOLD);
  assert.ok(hold.cargo_delay_days > 21);
  assert.equal(hold.reefer_flag, true);
  const salalah = option(c, "Divert to Salalah");
  assert.ok(salalah.cargo_delay_days <= 21);
  assert.equal(salalah.reefer_flag, false);
});

test("dangerous goods: acceptance is a task to confirm, and class 1 needs a UAE permit", () => {
  const c = computeCard();
  const salalah = option(c, "Divert to Salalah");
  assert.equal(check(salalah, "Dangerous goods").result, "unconfirmed");
  assert.equal(check(salalah, "Dangerous goods").blocking, false);
  assert.ok(salalah.confirm.some((t) => t.startsWith("Dangerous goods")), "Salalah's confirm list should include dangerous goods");
  assert.match(check(option(c, "Divert to Khor Fakkan"), "Dangerous goods").text, /class 1 needs UAE permit/);
});

test("flag and ownership risk, seizure: war premium x1.5 and listed diverts turn Critical", () => {
  const plain = computeCard();
  const linked = computeCard({ links_us_uk_il: true });
  assert.equal(plain.derived.war_block_high, 350000);
  assert.equal(linked.derived.war_block_high, 525000);
  for (const label of ["Divert to Khor Fakkan", "Divert to Fujairah", "Divert to Sohar"]) {
    assert.equal(option(plain, label).risk.tier, "High", label);
    assert.equal(option(linked, label).risk.tier, "Critical", label);
  }
  assert.equal(linked.pick, "Divert to Salalah");
});

test("a Critical option is never recommendable (P1, P2 and H1, with and without links)", () => {
  for (const position of ["P1", "P2", "H1"]) for (const links_us_uk_il of [false, true]) {
    const critical = computeCard({ position, links_us_uk_il }).options.filter((o) => o.risk.tier === "Critical");
    assert.ok(critical.length > 0, `${position}, links ${links_us_uk_il}: expected at least one Critical option to test`);
    for (const o of critical) assert.equal(o.recommendable, false, `${position}, links ${links_us_uk_il}: ${o.label}`);
  }
});

// In the check above, fuel or unconfirmed reefer plugs block every Critical option too, so it would pass even
// if the Critical rule were missing. Here those other gates are cleared, so only the Critical rule is left.
test("the Critical rule blocks on its own, with fuel, plugs and CSO sign-off all in place", () => {
  const cleared = { rob_t: 1000, cso_accepts_high_risk: true, reefer_confirmed_ports: ["Khor Fakkan", "Sohar"] };
  for (const position of ["P1", "P2", "H1"]) {
    const plain = computeCard({ ...cleared, position });
    const linked = computeCard({ ...cleared, position, links_us_uk_il: true });
    assert.deepEqual(option(plain, "Continue to Jebel Ali").blocked_by, ["Critical risk"], position);
    for (const label of ["Divert to Khor Fakkan", "Divert to Sohar"]) {
      assert.equal(option(plain, label).recommendable, true, `${position}: ${label} without links`);
      assert.deepEqual(option(linked, label).blocked_by, ["Critical risk"], `${position}: ${label} with links`);
    }
  }
});

test("GPS jamming: a bigger position buffer always needs more fuel (88.2, 90.9, 93.6 t)", () => {
  const need = [0, 20, 40].map((position_error_nm) => computeCard({ position_error_nm }).plan_fuel.need_t);
  assert.deepEqual(need, [88.2, 90.9, 93.6]);
  assert.ok(need[0] < need[1] && need[1] < need[2]);
});

test("situation changes mid-diversion (look-ahead, JWLA-033): escalate, or Salalah with CSO sign-off", () => {
  const extra_listed_ports = ["Sohar", "Duqm", "Salalah"];
  const c = computeCard({ extra_listed_ports });
  assert.equal(c.pick, null);
  assert.match(c.steps[0].text, /escalate to the CSO and master/);
  const signed = computeCard({ extra_listed_ports, cso_accepts_high_risk: true });
  assert.equal(signed.pick, "Divert to Salalah");
  assert.equal(signed.plan_total_usd, 7466807);
});

test("CSO sign-off plus confirmed plugs: Khor Fakkan, USD 2,487,578", () => {
  const c = computeCard({ cso_accepts_high_risk: true, reefer_confirmed_ports: ["Khor Fakkan"] });
  assert.equal(c.pick, "Divert to Khor Fakkan");
  assert.equal(c.plan_total_usd, 2487578);
});

test("port confirms before the hold ends: one step, divert to Salalah, USD 6,813,931", () => {
  const c = computeCard({ port_confirmed: true });
  assert.deepEqual(c.steps.map((s) => s.option), ["divert"]);
  assert.equal(c.pick, "Divert to Salalah");
  assert.equal(c.plan_total_usd, 6813931);
});

test("faster speed (18 kn): plan total USD 7,084,342", () => {
  assert.equal(computeCard({ speed_kn: 18 }).plan_total_usd, 7084342);
});

// Last on purpose: every card above has been computed by now, so this covers all of those inputs too.
test("the model does not change its default inputs", () => {
  computeCard({ rob_t: 300, position: "P1", reefer_confirmed_ports: ["Duqm"], extra_listed_ports: ["Sohar"] });
  assert.equal(JSON.stringify(DEFAULTS), defaultsAtStart);
});

console.log("\nCovered elsewhere (these two cases cannot be a model test):");
console.log("  - No approval before the deadline: the approval service (service/) and the card page (web/)");
console.log("  - The ship loses its internet link: the Inmarsat-C short form in the drafted messages (web/)");

console.log(`\n${passed} edge-case checks passed, ${failures.length} failed`);
if (failures.length) process.exit(1);
