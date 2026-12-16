// data.js: loads the JSON files in data/out/ for the card page (shapes: docs/INTERFACES.md, sections 1 to 4).
// Every file is optional. A file that is missing, malformed or breaks a replay rule is left out,
// and the page then shows the model's built-in text and says so. Plain ES module: runs in the browser and in Node.
import { DECISION_TIME, PORTS } from "../model/card_model.js";

const DECISION_DATE = DECISION_TIME.slice(0, 10);
const FILES = {
  events: ["events.json", "events/1"],
  ports: ["ports.json", "ports/1"],
  sources: ["sources.json", "sources/1"],
  fleet: ["fleet_state.json", "fleet/1"],
};
const isDate = (s) => typeof s === "string" && /^\d{4}-\d{2}-\d{2}/.test(s);
const isLate = (s) => s.slice(0, 10) > DECISION_DATE;

// Each check returns the first thing wrong with a file, or null if the page can use it.
const CHECKS = {
  events(d) {
    if (d.decision_time !== DECISION_TIME) return `its decision time is not ${DECISION_TIME}`;
    if (!Array.isArray(d.events) || !d.events.length) return "it holds no events";
    for (const e of d.events) {
      if (!["A", "B", "C", "U"].includes(e.grade)) return `${e.id} has no valid grade`;
      if (!isDate(e.first_public)) return `${e.id} has no first_public date`;
      if (isLate(e.first_public)) return `${e.id} was first public on ${e.first_public}, after the decision time`;
    }
    // The alert rule: a grade A trigger plus a grade A or B source from a different publisher.
    if (d.alert && d.alert.raised) {
      const find = (id) => d.events.find((e) => e.id === id);
      const trigger = find(d.alert.trigger);
      if (!trigger || trigger.grade !== "A") return "its alert has no grade A trigger";
      const second = (d.alert.confirmed_by || []).map(find)
        .some((e) => e && ["A", "B"].includes(e.grade) && e.publisher && e.publisher !== trigger.publisher);
      if (!second) return "its alert has no second source from a different publisher";
    }
    return null;
  },
  ports(d) {
    if (d.decision_time !== DECISION_TIME) return `its decision time is not ${DECISION_TIME}`;
    if (!Array.isArray(d.ports) || !d.ports.length) return "it holds no ports";
    for (const p of d.ports) {
      if (!Object.hasOwn(PORTS, p.name)) return `${p.name} is not a port the model knows`;
      if (!p.status) continue;
      if (!isDate(p.status.first_public)) return `${p.name}'s status has no first_public date`;
      if (isLate(p.status.first_public)) return `${p.name}'s status was first public on ${p.status.first_public}, after the decision time`;
    }
    return null;
  },
  sources(d) {
    if (!Array.isArray(d.publishers) || !d.publishers.length) return "it holds no publishers";
    const wrong = d.publishers.find((p) => p.can_alert && p.grade !== "A");
    return wrong ? `it lets ${wrong.publisher} (grade ${wrong.grade}) raise an alert` : null;
  },
  fleet(d) {
    const s = Array.isArray(d.ships) ? d.ships[0] : null;
    if (!s) return "it holds no ships";
    if (s.flags && s.flags.length) return `the ship report is incomplete (${s.flags.join("; ")})`;
    if (!isDate(s.report_time_utc)) return "the ship report has no time";
    if (Date.parse(s.report_time_utc) > Date.parse(DECISION_TIME)) return "the ship report is dated after the decision time";
    if (!Number.isFinite(s.rob_t)) return "the ship report has no fuel on board";
    return null;
  },
};

export function problemWith(key, json) {
  const schema = FILES[key][1];
  if (!json || json.schema !== schema) return `its schema is not "${schema}"`;
  try { return CHECKS[key](json); } catch { return "its shape doesn't match docs/INTERFACES.md"; }
}

// Returns { events, ports, sources, fleet, refused }. A missing file is undefined; a file that was found
// but can't be used is undefined too, with the reason in refused[key].
export async function loadData(base, get = (url) => fetch(url, { cache: "no-cache" })) {
  const out = { refused: {} };
  await Promise.all(Object.keys(FILES).map(async (key) => {
    let text;
    try {
      const r = await get(base + FILES[key][0]);
      if (!r.ok) return;
      text = await r.text();
    } catch { return; }
    let json = null, problem;
    try { json = JSON.parse(text); problem = problemWith(key, json); } catch { problem = "it isn't valid JSON"; }
    if (problem) out.refused[key] = problem; else out[key] = json;
  }));
  return out;
}

// The grey note a section shows when its file isn't in use.
export function fallbackNote(data, key, what) {
  const reason = data.refused[key];
  return reason ? `Pipeline data not used (${FILES[key][0]}: ${reason}); showing ${what}.` : `Pipeline data not loaded; showing ${what}.`;
}

// Labels follow the grade: C is never shown without "unconfirmed", nor U without "lead".
export const labelOf = (grade) => ({ A: "", B: "", C: "unconfirmed", U: "lead" }[grade] ?? "lead");

// Web links only (no javascript: or data:). One field can hold several links separated by semicolons.
export function links(field) {
  return String(field || "").split(/\s+/).map((u) => u.replace(/[;,]+$/, "")).filter((u) => {
    try { return ["https:", "http:"].includes(new URL(u).protocol); } catch { return false; }
  });
}
