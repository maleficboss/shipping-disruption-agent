// golden_summary.js: the summary of the Hormuz replay worked example that the golden file stores.
// Pure ES module (no Node APIs), so the demo page and the Node test run the same code.
import { computeCard, sensitivity, scoreReplay, rankAll, MODEL_VERSION } from "./card_model.js";
export function goldenSummary(input = {}) {
  const c = computeCard(input);
  const opt = (o) => ({ label: o.label, risk: o.risk.tier, recommendable: o.recommendable, blocked_by: o.blocked_by,
    nm: o.nm, extra_ship_days: o.extra_ship_days, cargo_delay_days: o.cargo_delay_days,
    fuel_need_t: o.fuel.need_t, fuel_margin_t: o.fuel.margin_t, fuel_ok: o.fuel.ok, refuel: o.fuel.refuel ? o.fuel.refuel.port : null,
    carrier_low: o.cost.carrier_low, carrier_high: o.cost.carrier_high, cargo: o.cost.cargo,
    total_low: o.cost.total_low, total_high: o.cost.total_high, lines: Object.fromEntries(Object.entries(o.cost.lines).map(([k, v]) => [k, v.usd])),
    war_risk_low: o.cost.war_risk.low, war_risk_high: o.cost.war_risk.high });
  return { model_version: MODEL_VERSION, decision_time: c.decision_time, derived: c.derived,
    options: c.options.map(opt), pick: c.pick, steps: c.steps, plan_fuel: c.plan_fuel, plan_total_usd: c.plan_total_usd,
    breakeven_days: c.breakeven_days, cheaper_blocked: c.cheaper_blocked, timeline: c.timeline,
    ranking_all: rankAll(c), sensitivity: sensitivity(input), replay_score: scoreReplay(c.steps) };
}
