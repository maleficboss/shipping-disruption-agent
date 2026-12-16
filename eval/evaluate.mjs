// evaluate.mjs: scores the decision card against what carriers actually did (design doc D11).
// Run: node eval/evaluate.mjs   Writes eval/report.json (shape in docs/INTERFACES.md section 7) and eval/report.md.
// Every figure in the reports comes from model/card_model.js or data/context/answer_key.csv; none is typed in here.
import { writeFileSync } from "node:fs";
import { ANSWER_KEY_SCORED, computeCard, DECISION_TIME, DEFAULTS, MODEL_VERSION, scoreReplay } from "../model/card_model.js";
import { answerKeyDifferences, readAnswerKey, scoredRows } from "./answer_key.mjs";

const stop = (message) => { console.error(`Reports not written: ${message}`); process.exit(1); };

// 1. The answer key. The report is only worth writing if the CSV and the model's list agree.
const rows = readAnswerKey();
const differences = answerKeyDifferences(rows, ANSWER_KEY_SCORED);
if (differences.length) stop(`the model's answer key does not match answer_key.csv.\n  ${differences.join("\n  ")}`);
const scored = scoredRows(rows);

// Scored rows must all have become public after the decision time, or the card could have seen its own answers.
const published = scored.map((r) => r.first_public).sort();
if (published[0] <= DECISION_TIME.slice(0, 10)) stop("a scored row was already public at the decision time.");

// 2. The card for the worked example, and the score of each of its steps.
const card = computeCard();
const scoreRows = (list) => scoreReplay(card.steps, list.map((r) => ({ id: r.action_id, option: r.card_option })));
const score = scoreRows(scored);

// The same score under a strict reading of D11's rule, which counts only ships outside the strait.
// The CSV's scope column says which rows cover ships already in the Gulf.
const inGulf = scored.filter((r) => /\bin(side)? the Gulf\b/.test(r.scope));
if (inGulf.length !== 1) stop(`expected one scored row for ships in the Gulf, found ${inGulf.length}, so the strict-rule caution needs rewriting.`);
const strict = scoreRows(scored.filter((r) => !inGulf.includes(r)));

// The card ID, built as docs/INTERFACES.md section 5 says: the FNV-1a 32-bit hash of the inputs as JSON.
const fnv1a = (text) => {
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(16).padStart(8, "0").toUpperCase();
};
const cardId = `HMZ-${fnv1a(JSON.stringify({ ...DEFAULTS }))}`;

const words = (option) => option.replace("_", " ");
const stepsMatching = (s) => (s.steps_matched === 2 && card.steps.length === 2 ? "both steps" : `${s.steps_matched} of ${card.steps.length} steps`);

// 3. The cautions. The second and fourth are worked out from the data, so they cannot go out of date unnoticed.
const port = card.options.find((o) => o.label === card.pick).dest;
const naming = scored.filter((r) => Object.values(r).some((v) => v.includes(port))).map((r) => r.action_id);
if (naming.length) stop(`the caution "No scored row names ${port}" is no longer true (see ${naming.join(", ")}).`);
const cautions = [
  "A two-step plan gets two chances to match, so each step is scored on its own",
  `No scored row names ${port}`,
  "The answer key records what carriers did, not proof that it was right",
  `Under the strict "ships outside the strait" rule, ${inGulf.map((r) => r.action_id).join(", ")} would not count, leaving ${strict.scored_rows} rows (${
    Object.entries(strict.split).filter(([, count]) => count).map(([option, count]) => `${words(option)} ${count}`).join(", ")}), and ${stepsMatching(strict)} still match`,
];

// 4. report.json
const report = {
  schema: "eval/1",
  generated_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
  card_id: cardId,
  scored_rows: score.scored_rows,
  split: score.split,
  per_step: score.per_step,
  answer_key_matches_model: differences.length === 0,
  cautions,
};

// 5. report.md
const n = score.scored_rows;
const usd = (x) => `USD ${x.toLocaleString("en-US")}`;
const title = (option) => words(option)[0].toUpperCase() + words(option).slice(1);
const table = (head, body) => [head, head.map(() => "---"), ...body].map((cells) => `| ${cells.join(" | ")} |`).join("\n");
const stepLine = (s, i) => `${s.step}. ${s.text} (${usd(s.cost_usd)}). ${score.per_step[i].match
  ? `Matches ${score.per_step[i].share} scored rows.` : "Matches no scored row."}`;
const gradeC = scored.filter((r) => r.source_grade === "C");
const gradeCSources = [...new Set(gradeC.map((r) => r.source))]
  .map((source) => [source, gradeC.filter((r) => r.source === source).length]).sort((a, b) => b[1] - a[1]);

const md = `# Replay score: the card against what carriers did

For the worked example, the card recommends a plan costing ${usd(card.plan_total_usd)} in total:

${card.steps.map(stepLine).join("\n")}

${stepsMatching(score).replace(/^b/, "B")} match actions that carriers took.

Card ${cardId}, model ${MODEL_VERSION}, decision time ${DECISION_TIME.slice(0, 10)} ${DECISION_TIME.slice(11, 16)} UTC.

## How it is scored

\`data/context/answer_key.csv\` lists ${rows.length} carrier actions. Only the ${n} marked "scoring only" are scored, and the card never sees them: they became public from ${published[0]} to ${published[n - 1]}, after the decision time. A step matches a row when both have the same card option.

${table(["Option", "Scored rows", "Rows"], Object.entries(score.split).map(([option, count]) =>
  [title(option), count, scored.filter((r) => r.card_option === option).map((r) => r.action_id).join(", ") || "none"]))}

${table(["Step", "Card option", "Matching rows", "Share"], score.per_step.map((s) =>
  [s.step, title(s.option), s.matched_rows.join(", ") || "none", s.share]))}

## What carriers did

${table(["Row", "Date", "Who", "What they did", "Card option", "Source (grade)"], scored.map((r) =>
  [r.action_id, r.date, `${r.carrier}: ${r.scope}`, r.action, title(r.card_option), `${r.source} (${r.source_grade})`]))}

Grade B is a carrier's own advisory. Grade C is trade press or ship tracking, which is unconfirmed.

## Read this with care

- **A two-step plan gets two chances to match.** So each step is scored on its own. A plan that only held would score ${score.split.hold} of ${n}, and one that only diverted ${score.split.divert} of ${n}.
- **No scored row names ${port}.** The rows show that carriers diverted, not that they chose this port.
- **The answer key is a record of what carriers did, not proof that it was right.** A match shows that other carriers made the same kind of choice, not that it was the best one. The evidence is thin too: ${gradeC.length} of the ${n} rows are grade C (${gradeCSources.map(([source, count]) => `${count} from ${source}`).join(", ")}).
- **One scored row is open to question.** ${cautions[3]}. That row covers ${inGulf.map((r) => `${r.carrier} ${r.scope}`).join(" and ")}.

Rebuild this page with \`node eval/evaluate.mjs\`.
`;

writeFileSync(new URL("./report.json", import.meta.url), JSON.stringify(report, null, 2) + "\n");
writeFileSync(new URL("./report.md", import.meta.url), md);

console.log(`Card ${cardId}: ${card.pick}, plan total ${usd(card.plan_total_usd)}`);
console.log(`Scored rows: ${n} (${Object.entries(score.split).map(([o, c]) => `${words(o)} ${c}`).join(", ")})`);
for (const s of score.per_step) console.log(`Step ${s.step} ${words(s.option)}: ${s.share} (${s.matched_rows.join(", ") || "no match"})`);
console.log("Wrote eval/report.json and eval/report.md");
