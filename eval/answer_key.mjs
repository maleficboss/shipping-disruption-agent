// answer_key.mjs: reads data/context/answer_key.csv and compares it with the model's built-in list.
// Used by answer_key.test.mjs and evaluate.mjs, so the test and the report apply the same rule.
import { readFileSync } from "node:fs";

// A small CSV parser: fields may be quoted, and quoted fields may hold commas, line breaks and "" for a quote mark.
export function parseCsv(text) {
  const rows = [];
  let row = [], field = "", quoted = false;
  const endField = () => { row.push(field); field = ""; };
  const endRow = () => { endField(); if (row.length > 1 || row[0] !== "") rows.push(row); row = []; };
  const src = text.replace(/^﻿/, "").replace(/\r\n/g, "\n");
  for (let i = 0; i < src.length; i++) {
    const ch = src[i];
    if (quoted) {
      if (ch !== '"') field += ch;
      else if (src[i + 1] === '"') { field += '"'; i += 1; }
      else quoted = false;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") endField();
    else if (ch === "\n") endRow();
    else field += ch;
  }
  if (quoted) throw new Error("CSV ends inside a quoted field");
  if (field !== "" || row.length) endRow();
  const [header, ...body] = rows;
  return body.map((cells, n) => {
    if (cells.length !== header.length) throw new Error(`CSV data row ${n + 1} has ${cells.length} fields, the header has ${header.length}`);
    return Object.fromEntries(header.map((name, i) => [name, cells[i]]));
  });
}

export const readAnswerKey = () =>
  parseCsv(readFileSync(new URL("../data/context/answer_key.csv", import.meta.url), "utf8"));

// Only rows whose "use" column is exactly "scoring only" may be scored.
export const scoredRows = (rows) => rows.filter((r) => r.use === "scoring only");

// Every difference between the CSV's scored rows and the model's list, in plain words. Empty means they match one for one.
export function answerKeyDifferences(rows, modelList) {
  const out = [];
  const scored = scoredRows(rows);
  for (const r of scored) {
    const inModel = modelList.filter((m) => m.id === r.action_id);
    if (inModel.length !== 1) out.push(`${r.action_id} is scored in the CSV but appears ${inModel.length} times in the model's list`);
    else if (inModel[0].option !== r.card_option) out.push(`${r.action_id} is "${r.card_option}" in the CSV but "${inModel[0].option}" in the model`);
  }
  for (const m of modelList) {
    const inCsv = rows.find((r) => r.action_id === m.id);
    if (!inCsv) out.push(`${m.id} is in the model's list but not in the CSV`);
    else if (!scored.includes(inCsv)) out.push(`${m.id} is in the model's list but the CSV marks it "${inCsv.use}"`);
  }
  return out;
}
