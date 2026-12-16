// data.test.mjs: the card page's loader accepts good pipeline files, refuses bad ones and never fails without them.
import { existsSync, readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { fallbackNote, labelOf, links, loadData, problemWith } from "./data.js";

let passed = 0;
const test = async (name, fn) => { await fn(); passed += 1; console.log("ok  " + name); };

const T = "2026-03-01T23:59:00Z";
const event = (id, grade, publisher, first_public = "2026-03-01") => ({ id, grade, publisher, first_public, date: first_public, event: "text", source: publisher, url: "https://example.org/" });
const events = (change = {}) => ({ schema: "events/1", decision_time: T, counts: {}, watch_items: [], flags: [],
  events: [event("T10", "A", "JMIC"), event("T14", "B", "Maersk"), event("T18", "U", "Arab News")],
  alert: { raised: true, trigger: "T10", confirmed_by: ["T14"], text: "Alert" }, ...change });
const port = (change = {}) => ({ schema: "ports/1", decision_time: T, ports: [{ name: "Salalah", status: null, stale: true, flags: [], ...change }] });
const ship = (change = {}) => ({ schema: "fleet/1", ships: [{ ship: "MV Scenario Express", report_time_utc: T, position: "P2", speed_kn: 14, rob_t: 600, ...change }] });
const serve = (files) => async (url) => {
  const name = url.split("/").pop();
  return name in files ? { ok: true, text: async () => (typeof files[name] === "string" ? files[name] : JSON.stringify(files[name])) } : { ok: false, text: async () => "" };
};

await test("with no files at all, nothing loads and nothing breaks", async () => {
  const d = await loadData("x/", serve({}));
  assert.deepEqual(d, { refused: {} });
  assert.equal(fallbackNote(d, "events", "the model's built-in summary"), "Pipeline data not loaded; showing the model's built-in summary.");
  assert.deepEqual(await loadData("x/", async () => { throw new Error("offline"); }), { refused: {} });
});

await test("good files load, and one missing file doesn't stop the others", async () => {
  const d = await loadData("x/", serve({ "events.json": events(), "ports.json": port(), "fleet_state.json": ship() }));
  assert.equal(d.events.events.length, 3);
  assert.equal(d.ports.ports[0].name, "Salalah");
  assert.equal(d.fleet.ships[0].rob_t, 600);
  assert.equal(d.sources, undefined);
  assert.deepEqual(d.refused, {});
});

await test("a wrong schema or broken JSON is refused with a reason", async () => {
  const d = await loadData("x/", serve({ "events.json": events({ schema: "events/2" }), "ports.json": "{ not json" }));
  assert.equal(d.events, undefined);
  assert.match(fallbackNote(d, "events", "x"), /events\.json: its schema is not "events\/1"/);
  assert.match(d.refused.ports, /valid JSON/);
});

await test("look-ahead is refused: events, port status and ship report after the decision time", () => {
  assert.match(problemWith("events", events({ events: [event("T19", "A", "JMIC", "2026-03-02")], alert: null })), /T19 .*after the decision time/);
  assert.match(problemWith("ports", port({ status: { first_public: "2026-03-02" } })), /Salalah.*after the decision time/);
  assert.match(problemWith("fleet", ship({ report_time_utc: "2026-03-02T08:00:00Z" })), /after the decision time/);
  assert.match(problemWith("fleet", ship({ flags: ["POSITION: missing"] })), /incomplete \(POSITION: missing\)/);
});

await test("an alert needs a grade A trigger and a grade A or B source from another publisher", () => {
  const alert = (trigger, confirmed_by) => problemWith("events", events({ alert: { raised: true, trigger, confirmed_by } }));
  assert.equal(alert("T10", ["T14"]), null);
  assert.match(alert("T14", ["T10"]), /no grade A trigger/);
  assert.match(alert("T10", []), /no second source/);
  assert.match(alert("T10", ["T10"]), /no second source/);
  assert.match(alert("T10", ["T18"]), /no second source/);
  assert.equal(problemWith("events", events({ alert: null })), null);
});

await test("only grade A may raise alerts, and ports must be ones the model knows", () => {
  const sources = (grade) => ({ schema: "sources/1", publishers: [{ publisher: "X", grade, can_alert: true }] });
  assert.equal(problemWith("sources", sources("A")), null);
  assert.match(problemWith("sources", sources("B")), /grade B/);
  assert.match(problemWith("ports", port({ name: "Atlantis" })), /Atlantis/);
});

await test("grade C is always labelled unconfirmed and grade U a lead", () => {
  assert.deepEqual(["A", "B", "C", "U"].map(labelOf), ["", "", "unconfirmed", "lead"]);
});

await test("only web links are shown, and a field with two links gives both", () => {
  assert.deepEqual(links("https://a.org/x ; https://b.org/y"), ["https://a.org/x", "https://b.org/y"]);
  assert.deepEqual(links("https://a.org/x; https://b.org/y"), ["https://a.org/x", "https://b.org/y"]);
  assert.deepEqual(links("javascript:alert(1) data:text/html,x"), []);
  assert.deepEqual(links(undefined), []);
});

// The real files, once they are committed: the live page must be able to use them.
for (const [key, name] of [["events", "events.json"], ["ports", "ports.json"], ["sources", "sources.json"], ["fleet", "fleet_state.json"]]) {
  const file = new URL(`../data/out/${name}`, import.meta.url);
  if (!existsSync(file)) { console.log(`skip  data/out/${name} not there yet`); continue; }
  await test(`the page accepts data/out/${name}`, () => assert.equal(problemWith(key, JSON.parse(readFileSync(file, "utf8"))), null));
}

console.log(`\n${passed} data checks passed`);
