// answer_key.test.mjs: the model's built-in answer key matches data/context/answer_key.csv.
// Run: node eval/answer_key.test.mjs   (Node 18 or later; no packages needed)
// If a check fails, do not change the expected value to make it pass: raise it in docs/CHANGE_REQUESTS.md.
import assert from "node:assert/strict";
import { ANSWER_KEY_SCORED } from "../model/card_model.js";
import { answerKeyDifferences, readAnswerKey, scoredRows } from "./answer_key.mjs";

// Every check runs even if an earlier one fails, so one run shows everything that is wrong.
let passed = 0;
const failures = [];
const test = (name, fn) => {
  try { fn(); passed += 1; console.log("ok    " + name); }
  catch (err) { failures.push(name); console.error("FAIL  " + name + "\n      " + err.message.replace(/\n/g, "\n      ")); }
};

const rows = readAnswerKey();
console.log(`Answer key: ${rows.length} rows in answer_key.csv, ${ANSWER_KEY_SCORED.length} in the model's list`);

test("every CSV row has its own ID and is marked scoring only, not scored or input", () => {
  assert.equal(new Set(rows.map((r) => r.action_id)).size, rows.length, "an action_id appears twice");
  for (const r of rows) assert.match(r.use, /^(scoring only$|not scored|input )/, `${r.action_id} has an unknown "use" value: "${r.use}"`);
});

test("exactly eight rows are marked scoring only: AK08, 09, 11, 12, 13, 14, 17, 18", () => {
  assert.deepEqual(scoredRows(rows).map((r) => r.action_id), ["AK08", "AK09", "AK11", "AK12", "AK13", "AK14", "AK17", "AK18"]);
});

test("the model's list matches those rows one for one, by ID and card option", () => {
  assert.deepEqual(answerKeyDifferences(rows, ANSWER_KEY_SCORED), []);
  assert.deepEqual(ANSWER_KEY_SCORED.map((m) => [m.id, m.option]), scoredRows(rows).map((r) => [r.action_id, r.card_option]));
});

test("no row marked not scored or input is in the model's list", () => {
  const modelIds = ANSWER_KEY_SCORED.map((m) => m.id);
  const barred = rows.filter((r) => r.use.startsWith("not scored") || r.use.startsWith("input ")).map((r) => r.action_id);
  assert.ok(barred.length > 0, "expected some rows that must not be scored");
  assert.deepEqual(barred.filter((id) => modelIds.includes(id)), []);
});

console.log(`\n${passed} answer-key checks passed, ${failures.length} failed`);
if (failures.length) process.exit(1);
