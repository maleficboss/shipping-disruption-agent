// card_cli.mjs: the card, its messages and the approval rules, for the Python service.
// It reads JSON on standard input and prints JSON, for example:
//   echo '{"inputs": {"rob_t": 150}}' | node service/card_cli.mjs
// inputs: only what differs from DEFAULTS. Optional: rows (this card version's log rows) and now (replay time) add each
// message's state; action {message_id, approver, role, decision, draft_text, edit_text} adds "refused": the reason, or null.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { computeCardSafe } from "../model/card_guard.js";
import { DEFAULTS } from "../model/card_model.js";
import { canonical, cardIdOf, clockText, drafts, MODEL_SPEEDS, refusal, stateFrom } from "../web/drafts.js";

// The service takes inputs from outside, so a misspelt name or a wrong type must stop here, not give a wrong card.
function problemWith(inputs) {
  if (inputs === null || typeof inputs !== "object" || Array.isArray(inputs)) return "inputs must be an object";
  for (const [k, v] of Object.entries(inputs)) {
    if (!Object.hasOwn(DEFAULTS, k)) return `unknown input: ${k}`;
    const d = DEFAULTS[k];
    const ok = k === "position" ? v === null || typeof v === "string" : k === "speed_kn" ? MODEL_SPEEDS.includes(v)
      : Array.isArray(d) ? Array.isArray(v) && v.every((x) => typeof x === "string") : typeof d === "number" ? Number.isFinite(v) : typeof v === typeof d;
    if (!ok) return `${k} can't be ${JSON.stringify(v)}`;
  }
  return null;
}

function run({ inputs = {}, rows = [], now = null, action = null }) {
  const bad = problemWith(inputs);
  if (bad) return { error: bad };
  const p = { ...DEFAULTS, ...inputs };
  const card = { ...computeCardSafe(p), id: cardIdOf(p) };
  const { card_issued, backup_approver_after, decision_deadline } = card.timeline;
  const messages = drafts(card, p).map((m) => ({ ...m, state: stateFrom(rows.filter((r) => r.message_id === m.key)) }));
  const out = {
    card_id: card.id, model_version: card.model_version, input_hash: createHash("sha256").update(canonical(p)).digest("hex"),
    inputs: Object.fromEntries(Object.entries(p).filter(([k, v]) => JSON.stringify(v) !== JSON.stringify(DEFAULTS[k]))),
    pick: card.pick, pick_option: card.pick_option, steps: card.steps, plan_total_usd: card.plan_total_usd,
    timeline: { card_issued, backup_approver_after, decision_deadline }, messages,
  };
  if (action) {
    const m = messages.find((x) => x.key === action.message_id);
    out.refused = m ? refusal(m, m.state, action, clockText(now)) : `This card has no message called ${action.message_id}.`;
  }
  return out;
}

let result;
try { result = run(JSON.parse(readFileSync(0, "utf8"))); } catch (err) { result = { error: err.message }; }
console.log(JSON.stringify(result));
