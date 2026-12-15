// test_card_model.mjs: the golden test plus the safety properties from Part D5 of the design doc.
// Run: node test_card_model.mjs   (Node 18 or later; no packages needed)
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { computeCard, DEFAULTS } from "./card_model.js";
import { goldenSummary } from "./golden_summary.js";

let passed = 0;
const test = (name, fn) => { fn(); passed += 1; console.log("ok  " + name); };

test("worked example matches worked_example_expected.json exactly", () => {
  const expected = JSON.parse(readFileSync(new URL("./worked_example_expected.json", import.meta.url), "utf8"));
  assert.deepEqual(JSON.parse(JSON.stringify(goldenSummary())), expected);
});

test("pick is hold at P2 then divert to Salalah, plan total USD 7,116,807", () => {
  const c = computeCard();
  assert.equal(c.steps.length, 2);
  assert.equal(c.steps[0].option, "hold");
  assert.equal(c.steps[1].option, "divert");
  assert.match(c.pick, /Salalah/);
  assert.equal(c.plan_total_usd, 7116807);
  assert.equal(c.breakeven_days, 45);
});

test("a Critical option is never recommended", () => {
  for (const position of ["P1", "P2", "H1"]) for (const links of [false, true]) {
    const c = computeCard({ position, links_us_uk_il: links });
    for (const o of c.options) if (o.risk.tier === "Critical") assert.equal(o.recommendable, false, o.label);
  }
});

test("every recommended plan keeps the fuel reserve, or is a hold with a reachable refuel stop", () => {
  for (let rob = 100; rob <= 900; rob += 50) for (const speed_kn of [14, 18]) for (const position of ["P1", "P2"]) {
    const c = computeCard({ rob_t: rob, speed_kn, position });
    if (!c.pick) continue;
    const ok = c.plan_fuel.margin_t >= 0 || (c.pick_option === "hold" && c.plan_fuel.refuel);
    assert.ok(ok, `rob ${rob} t, ${speed_kn} kn, ${position}: ${c.pick} margin ${c.plan_fuel.margin_t}`);
  }
});

test("a full Salalah falls back to holding", () => {
  const c = computeCard({ salalah_full: true });
  assert.equal(c.pick_option, "hold");
});

test("CSO sign-off plus confirmed plugs at Khor Fakkan makes it the pick", () => {
  const c = computeCard({ cso_accepts_high_risk: true, reefer_confirmed_ports: ["Khor Fakkan"] });
  assert.match(c.pick, /Khor Fakkan/);
});

test("defaults are not changed by computeCard", () => {
  const before = JSON.stringify(DEFAULTS);
  computeCard({ rob_t: 300 });
  assert.equal(JSON.stringify(DEFAULTS), before);
});

console.log(`\n${passed} tests passed`);
