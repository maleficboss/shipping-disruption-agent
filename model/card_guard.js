// card_guard.js: computeCard for positions that come from outside (a ship report, the command line).
// The model knows the routes from P1, P2 and H1 only. From anywhere else it can't work out an option and would crash,
// so a person has to decide. This file holds no formulas: card_model.js stays the one source of every number.
import { computeCard, DECISION_TIME, DEFAULTS, EVENT, MODEL_VERSION, POSITIONS } from "./card_model.js";

// The approval times depend only on the decision time, so they are read once from the model's own worked example.
const { card_issued, backup_approver_after, decision_deadline } = computeCard().timeline;

export const OFF_ROUTE_TEXT = "The ship's position is outside version 1's route table, so no option can be worked out. The duty ops manager and the CSO must decide";

// Same shape as computeCard's card. With a position the model doesn't know, every option and figure is empty or null.
// Leaving position out means the default, P2, as in computeCard.
export function computeCardSafe(inputs = {}) {
  const p = { ...DEFAULTS, ...inputs };
  if (Object.hasOwn(POSITIONS, p.position)) return computeCard(inputs);
  return { model_version: MODEL_VERSION, decision_time: DECISION_TIME, inputs: p, derived: null,
    event: EVENT, options: [], best: {}, ranked: [], pick: null, plan_fuel: null, pick_option: null,
    steps: [{ step: 1, option: "escalate", text: OFF_ROUTE_TEXT, cost_usd: null }],
    plan_total_usd: null, breakeven_days: null, cheaper_blocked: [],
    timeline: { card_issued, backup_approver_after, decision_deadline, hold_until: null, eta_pick: null, original_eta_jebel_ali: null } };
}
