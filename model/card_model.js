// card_model.js: the fuel, cost and ranking model behind the disruption decision card.
// One source of truth: the design doc's formulas, the worked example and the demo all run this file.
// Plain ES module, no dependencies; runs in Node 18+ and in the browser.
// Version 1.0.1, 12 Dec 2026 (1.0.0 plus: refuel stops must be reachable above the reserve; refuel planned for hold only). Every input carries a status (sourced / assumed / derived) in INPUT_META.

export const MODEL_VERSION = "1.0.1 (12 Dec 2026)";
export const DECISION_TIME = "2026-03-01T23:59:00Z";

// ---------------------------------------------------------------------------------------------
// 1. Inputs. Defaults are the Hormuz replay worked example. Change any of them in the demo.
// ---------------------------------------------------------------------------------------------
export const DEFAULTS = {
  position: "P2",            // P2 = 20.00N 62.00E (scenario_brief.md); P1 and H1 also supported
  speed_kn: 14,              // 14 or 18
  burn_14: 45.5,             // t/day at 14 kn (vessel_profile.csv, assumed, scaled)
  burn_18: 85.0,             // t/day at 18 kn (vessel_profile.csv, assumed, scaled)
  burn_hold: 10.3,           // t/day holding or drifting (vessel_profile.csv, assumed, scaled)
  rob_t: 600,                // fuel on board at decision time (scenario_brief.md, assumed)
  reserve_t: 137,            // safety reserve = 3 days x 45.5 (vessel_profile.csv, assumed)
  position_error_nm: 20,     // fuel-check buffer for GNSS interference (UKMTO 003-26 warns of it; size assumed)
  fuel_price: 515,           // USD/t VLSFO Fujairah 27 Feb 2026 (cost_sheet.csv, OPIS, grade C)
  hire_per_day: 66572,       // USD/day New ConTex 6,500 TEU 12-month, 26 Feb 2026 (cost_sheet.csv, grade C)
  hull_value: 50e6,          // USD (cost_sheet.csv, assumed, derived from a 10 Feb 2026 valuation)
  war_rate_low: 0.002,       // share of hull value per 7-day block (team decision 1, assumed)
  war_rate_high: 0.007,
  links_us_uk_il: false,     // ship has US, UK or Israeli links (scenario: no)
  link_multiplier: 1.5,      // assumed; Reuters 8 Feb 2024 (grade U lead): linked ships paid 25-50% more
  n20: 1640,                 // 20 ft boxes: 1,600 dry + 40 dangerous goods (scenario_brief.md)
  n40: 1400,                 // 40 ft dry
  nReefer: 200,              // 40 ft reefers
  nDG: 40, nDGclass1: 4,     // dangerous goods boxes, of which IMDG class 1.4S
  value_per_teu: 40000,      // USD per dry or DG TEU (scenario_brief.md, assumed)
  value_per_reefer: 80000,   // USD per reefer box (scenario_brief.md, assumed)
  carrying_rate_year: 0.15,  // inventory carrying cost, share of cargo value per year (assumed)
  surcharge_20: 2000, surcharge_40: 3000, surcharge_reefer: 4000, // CMA CGM ECS scale, 28 Feb 2026 (grade B)
  closure_days: 60,          // planning assumption: days until the strait reopens (assumed; set by the ops manager)
  review_hours: 48,          // hold window while the alternate port confirms (assumed)
  port_days: 1.5,            // discharge time for this call (assumed); only matters for a ship trapped inside
  road_circuity: 1.3,        // road km = great-circle km x this (assumed; checked against two road distances)
  truck_20_per_km: 1.2,      // USD per km per 20 ft box (assumed)
  truck_40_per_km: 1.5,      // USD per km per 40 ft box (assumed)
  reefer_truck_factor: 1.3,  // reefer trucking costs this much more than dry (assumed)
  truck_fixed_per_box: 150,  // USD per box: gate, loading, documents (assumed)
  border_fee_oman_uae: 100,  // USD per box, Oman to UAE transit (assumed)
  border_fee_saudi_uae: 200, // USD per box, Saudi Arabia to UAE transit (assumed)
  truck_km_per_day: 500,     // (assumed)
  clearance_per_day: 300,    // boxes per day the alternate port can load onto trucks (assumed)
  free_storage_days: 5,      // (assumed)
  storage_per_teu_day: 15,   // USD per TEU per day after free time at the alternate port (assumed)
  reefer_power_per_day: 50,  // USD per reefer per day plugged in ashore (assumed)
  reefer_max_delay_days: 21, // longest delay the reefer cargo is assumed to tolerate (assumed)
  turnback_storage_per_teu_day: 5, // USD per TEU per day stored at the turn-back port (assumed)
  handling_per_move: 120,    // USD per box per extra crane move (assumed)
  relay_per_teu: 400,        // USD per TEU to relay from the turn-back port to Jebel Ali later (assumed)
  eov_invoked: true,         // carrier invokes the B/L war clause (End of Voyage) for divert, reroute, turn back
  port_confirmed: false,     // the alternate port has confirmed berth, reefer plugs and cargo acceptance
  cso_accepts_high_risk: false, // CSO and master sign off a High-risk option (listed waters)
  salalah_full: false,       // edge-case switch: Salalah yard full
  reefer_confirmed_ports: [], // ports whose agent has confirmed plugs for every reefer (e.g. ["Duqm"])
  fujairah_bunker_fm: false, // edge-case switch: Fujairah bunker suppliers in force majeure (also cuts Khor Fakkan barges)
  bunker_unavailable_ports: [], // edge-case switch: bunker ports outside listed waters with no fuel (e.g. ["Duqm"])
  extra_listed_ports: [],    // fresh-card illustration only: ports listed after the decision time (JWLA-033, 3 Mar 2026, adds Oman)
};

// Status and source of each input, used by the doc's input table and the demo's tooltips.
export const INPUT_META = {
  speed_kn: ["assumed", "scenario_brief.md: 14 kn service, 18 kn available"],
  burn_14: ["assumed", "vessel_profile.csv: 53.5 t/day x (6500/8293)^(2/3), ShipUniverse model ship (grade U)"],
  burn_18: ["assumed", "vessel_profile.csv: 100 t/day x 0.850; cross-check 82.2 t/day (Notteboom & Carriou)"],
  burn_hold: ["assumed", "vessel_profile.csv: 12.1 t/day x 0.850"],
  rob_t: ["assumed", "scenario_brief.md"],
  reserve_t: ["assumed", "vessel_profile.csv: 3 days x 45.5 t/day, rounded up"],
  position_error_nm: ["assumed", "UKMTO Advisory 003-26 (28 Feb 2026, grade A) warns of electronic interference"],
  fuel_price: ["sourced", "OPIS Global Marine Fuels Report, Fujairah VLSFO 27 Feb 2026 (grade C)"],
  hire_per_day: ["sourced", "VHSS New ConTex week 9, 26 Feb 2026, 6,500 TEU 12-month (grade C)"],
  hull_value: ["assumed", "derived from Rio Grande valuation, Hellenic Shipping News 10 Feb 2026 (grade C)"],
  war_rate_low: ["assumed", "team decision 1: June 2025 Gulf precedent 0.2% (S&P Global, 19 Jun 2025, grade C)"],
  war_rate_high: ["assumed", "team decision 1: June 2025 Israeli-ports precedent 0.7% (S&P Global, 19 Jun 2025)"],
  link_multiplier: ["assumed", "Reuters, 8 Feb 2024 (grade U lead): US/UK/Israel-linked ships paid 25-50% more"],
  value_per_teu: ["assumed", "scenario_brief.md"], value_per_reefer: ["assumed", "scenario_brief.md"],
  carrying_rate_year: ["assumed", "scenario_brief.md"],
  surcharge_20: ["sourced", "CMA CGM Advisory 2, 28 Feb 2026 (grade B); applied as a stand-in (assumed)"],
  closure_days: ["assumed", "planning horizon; the card also shows the break-even"],
  review_hours: ["assumed", "two JMIC daily updates"], port_days: ["assumed", ""],
  road_circuity: ["assumed", "checked: Salalah-Dubai 1,226 km (Bayut, grade U) vs 905 x 1.3 = 1,177 km to Jebel Ali; Sohar-Jebel Ali 214 km (Rome2Rio, grade U) vs 224 km"],
  truck_20_per_km: ["assumed", ""], truck_40_per_km: ["assumed", ""], reefer_truck_factor: ["assumed", ""],
  truck_fixed_per_box: ["assumed", ""], border_fee_oman_uae: ["assumed", ""], border_fee_saudi_uae: ["assumed", ""],
  truck_km_per_day: ["assumed", ""], clearance_per_day: ["assumed", ""], free_storage_days: ["assumed", ""],
  storage_per_teu_day: ["assumed", ""], reefer_power_per_day: ["assumed", ""], reefer_max_delay_days: ["assumed", ""],
  turnback_storage_per_teu_day: ["assumed", ""], handling_per_move: ["assumed", ""], relay_per_teu: ["assumed", ""],
  bunker_unavailable_ports: ["edge-case switch", "set when a port agent reports no fuel"],
  extra_listed_ports: ["look-ahead illustration", "JWLA-033 (JWC, 3 Mar 2026, grade A) lists Oman; published after the decision time, so never a replay input"],
};

// ---------------------------------------------------------------------------------------------
// 2. Fixed replay data (only rows with first_public <= 2026-03-01 and replay_use = input).
// ---------------------------------------------------------------------------------------------
// Sea distances in nm and whether the route enters waters listed by JWC on 1 Mar (JWLA-032).
// Source: route_distances.csv (12 Dec 2026); Jeddah and the Mundra relay leg from route_extension.py.
export const ROUTES = {
  P2: { "Jebel Ali": [627, true], "Khor Fakkan": [452, true], "Fujairah": [445, true], "Sohar": [415, true],
        "Duqm": [242, false], "Salalah": [499, false], "Colombo": [1311, false], "Nhava Sheva": [622, false],
        "Mundra": [461, false], "H1": [106, false], "Jeddah": [1839, true] },
  P1: { "Jebel Ali": [294, true], "Khor Fakkan": [127, true], "Fujairah": [123, true], "Sohar": [102, true],
        "Duqm": [378, true], "Salalah": [664, true], "Colombo": [1635, true], "Nhava Sheva": [895, true],
        "Mundra": [674, true], "H1": [227, true] },
  H1: { "Jebel Ali": [521, true], "Khor Fakkan": [346, true], "Fujairah": [339, true], "Sohar": [309, true],
        "Duqm": [217, false], "Salalah": [502, false], "Colombo": [1411, false], "Nhava Sheva": [689, false],
        "Mundra": [490, false] },
};
export const RELAY_TO_JEBEL_ALI_NM = { "Mundra": 967, "Nhava Sheva": 1189, "Colombo": 1929 };
export const POSITIONS = {
  P2: { label: "P2 Arabian Sea, 20.00N 62.00E", inListed: false },
  P1: { label: "P1 Gulf of Oman approach, 24.50N 58.50E", inListed: true },
  H1: { label: "H1 holding area off Ras al Hadd, 21.50N 61.00E", inListed: false },
};
// Great-circle km to Jebel Ali (route_extension.py); road km = this x road_circuity.
export const GC_KM_TO_JA = { "Khor Fakkan": 140, "Fujairah": 136, "Sohar": 172, "Duqm": 657, "Salalah": 905, "Jeddah": 1666 };

// Port facts (ports.csv) and status as known at 23:59 UTC on 1 Mar (port_status_by_date.csv, input rows).
// check values: "pass" | "fail" | "unconfirmed"
export const PORTS = {
  "Jebel Ali":   { country: "UAE",  listed: true,  draft: "pass", draftText: "booked destination", reefer: "pass", reeferText: "booked destination", dg: "pass", bunkers: "unconfirmed",
                   status: "halted after a berth fire (Arab News, grade U lead; unconfirmed)", border: 0 },
  "Khor Fakkan": { country: "UAE",  listed: true,  draft: "pass", draftText: "16.0 m", reefer: "unconfirmed", dg: "permit",
                   bunkers: "barge from Fujairah", status: "no port report; JMIC Update 001 reports congestion at UAE ports", border: 0 },
  "Fujairah":    { country: "UAE",  listed: true,  draft: "fail", draftText: "13.0 m arrival limit", reefer: "unconfirmed", dg: "unconfirmed",
                   bunkers: "yes, at anchorage", status: "no port report", border: 0 },
  "Sohar":       { country: "Oman", listed: false, draft: "pass", draftText: "18 m", reefer: "unconfirmed", dg: "unconfirmed",
                   bunkers: "yes, at anchorage", status: "no status found for 28 Feb to 1 Mar (gap)", border: 1 },
  "Duqm":        { country: "Oman", listed: false, draft: "pass", draftText: "18 m", reefer: "unconfirmed", dg: "unconfirmed",
                   bunkers: "yes (offered)", status: "no port report", border: 1 },
  "Salalah":     { country: "Oman", listed: false, draft: "pass", draftText: "16-18 m", reefer: "pass", reeferText: "more than 1,500 plugs",
                   dg: "unconfirmed", bunkers: "yes, by barge (FECO)", status: "no port report", border: 1 },
  "Mundra":      { country: "India", listed: false, draft: "unconfirmed", reefer: "unconfirmed", dg: "unconfirmed", bunkers: "unconfirmed", status: "no report; specs not checked (gap)", border: 0 },
  "Nhava Sheva": { country: "India", listed: false, draft: "unconfirmed", reefer: "unconfirmed", dg: "unconfirmed", bunkers: "unconfirmed", status: "no report; specs not checked (gap)", border: 0 },
  "Colombo":     { country: "Sri Lanka", listed: false, draft: "unconfirmed", reefer: "unconfirmed", dg: "unconfirmed", bunkers: "unconfirmed", status: "last port of call; specs not checked (gap)", border: 0 },
  "Jeddah":      { country: "Saudi Arabia", listed: true, draft: "unconfirmed", reefer: "unconfirmed", dg: "unconfirmed", bunkers: "unconfirmed",
                   status: "Saudi Red Sea coast listed (JWLA-032); route crosses the listed Gulf of Aden and Southern Red Sea", border: 2 },
};
export const BUNKER_PORTS_OUTSIDE_LISTED = ["Duqm", "Salalah"]; // bunkers available, not listed on 1 Mar

// The event, as the agent could see it on 1 Mar (grade A first; each checked against a second source).
export const EVENT = {
  headline: "Strait of Hormuz: Iran reportedly bans transit; regional maritime threat CRITICAL",
  sources: [
    { grade: "A", date: "2026-02-28", text: "UKMTO Advisory 003-26: significant military activity in the Gulf, Gulf of Oman, North Arabian Sea and Strait of Hormuz; expect AIS and electronic interference", url: "https://www.ukmto.org/-/media/ukmto/products/20260228-ukmto_advisory_003-26.pdf?rev=710b60f8f5e84104ac02facdc95305f9" },
    { grade: "A", date: "2026-02-28", text: "JMIC Advisory Note 001-26: Iran reportedly bans transit by VHF hails; no official closure; threat SIGNIFICANT", url: "https://www.ukmto.org/-/media/ukmto/products/001-jmic-advisory-note-28_feb_2026.pdf" },
    { grade: "A", date: "2026-03-01", text: "JMIC Update 001: threat raised to CRITICAL after attacks on merchant ships in the Gulf of Oman, Musandam approaches and UAE waters", url: "https://www.ukmto.org/-/media/ukmto/products/jmic-advisory-note-update_01_01_mar_2026.pdf?rev=23972d78c966469992955635ade7a80d" },
    { grade: "B", date: "2026-03-01", text: "Steamship Mutual L.478: Gulf and Gulf of Oman war cover cancelled 72 hours after 00:00 GMT 1 Mar", url: "https://www.steamshipmutual.com/l478-war-risks-notice-cancellation" },
    { grade: "B", date: "2026-03-01", text: "Maersk and Hapag-Lloyd suspend Hormuz transits; MSC and CMA CGM order Gulf-bound ships to shelter", url: "https://www.maersk.com/news/articles/2026/03/01/me11-mecl-rerouting-cape-of-good-hope-march" },
  ],
  confirmation: "Alert raised by JMIC Update 001 (grade A) and confirmed by a second, independent source: Steamship Mutual L.478 and four carrier notices (grade B).",
};

// ---------------------------------------------------------------------------------------------
// 3. Formulas.
// ---------------------------------------------------------------------------------------------
const r0 = (x) => Math.round(x);
const r1 = (x) => Math.round(x * 10) / 10;
const r2 = (x) => Math.round(x * 100) / 100;

export function derived(p) {
  const burn = p.speed_kn === 18 ? p.burn_18 : p.burn_14;
  const teu = p.n20 + 2 * p.n40 + 2 * p.nReefer;
  const boxes = p.n20 + p.n40 + p.nReefer;
  const cargo_value = (p.n20 + 2 * p.n40) * p.value_per_teu + p.nReefer * p.value_per_reefer;
  const carry_per_day = cargo_value * p.carrying_rate_year / 365;              // cargo owners' cost of delay
  const surcharge = p.n20 * p.surcharge_20 + p.n40 * p.surcharge_40 + p.nReefer * p.surcharge_reefer;
  const hold_per_day = p.hire_per_day + p.burn_hold * p.fuel_price + carry_per_day;
  const war_block = (rate) => rate * p.hull_value * (p.links_us_uk_il ? p.link_multiplier : 1);
  return { burn, teu, boxes, cargo_value, carry_per_day, surcharge, hold_per_day, war_block };
}

const days = (nm, kn) => nm / (kn * 24);

// Plan = the original voyage from the current position to Jebel Ali through the strait, at the 14 kn service speed.
export const PLAN_SPEED_KN = 14;
function planOf(p, d) {
  const nm = ROUTES[p.position]["Jebel Ali"][0];
  return { nm, sail_days: days(nm, PLAN_SPEED_KN), fuel_t: days(nm, PLAN_SPEED_KN) * p.burn_14 };
}
// A port listed after the decision time (fresh-card illustration) makes its port and every route to it listed.
const extraListed = (p, port) => (p.extra_listed_ports || []).includes(port);
const routeListed = (p, from, dest) => ROUTES[from][dest][1] || extraListed(p, dest);
// A ship that starts inside listed waters must leave them whatever it does; judge each option's risk on the route after exit (from H1).
function listedForRisk(p, dest, listed) {
  if (!POSITIONS[p.position].inListed) return listed;
  return ROUTES.H1[dest] ? routeListed(p, "H1", dest) : true;
}

// Onward trucking from an alternate port to Jebel Ali, and the waiting it causes.
function onward(p, d, port) {
  const road_km = GC_KM_TO_JA[port] * p.road_circuity;
  const fee = PORTS[port].border === 1 ? p.border_fee_oman_uae : PORTS[port].border === 2 ? p.border_fee_saudi_uae : 0;
  const c20 = p.truck_20_per_km * road_km + p.truck_fixed_per_box + fee;
  const c40 = p.truck_40_per_km * road_km + p.truck_fixed_per_box + fee;
  const cRf = p.truck_40_per_km * p.reefer_truck_factor * road_km + p.truck_fixed_per_box + fee;
  const trucking = p.n20 * c20 + p.n40 * c40 + p.nReefer * cRf;
  const N = d.boxes / p.clearance_per_day;                  // days to clear every box out of the port
  const wait_avg = N / 2;                                    // average box waits half the clearing period
  const storage = d.teu * Math.max(0, N - p.free_storage_days) ** 2 / (2 * N) * p.storage_per_teu_day;
  const reefer_power = p.nReefer * wait_avg * p.reefer_power_per_day;
  const border_days = PORTS[port].border ? 0.5 * PORTS[port].border : 0;
  const road_days = road_km / p.truck_km_per_day + border_days;
  return { road_km, c20, c40, cRf, trucking, N, wait_avg, storage, reefer_power, road_days };
}

function warRisk(p, d, listed, blocks) {
  if (!listed) return { low: 0, high: 0, blocks: 0 };
  return { low: blocks * d.war_block(p.war_rate_low), high: blocks * d.war_block(p.war_rate_high), blocks };
}

// Port checks; "blocking" problems stop a recommendation, the rest become confirm-before-approval tasks.
export function portChecks(p, port) {
  const f = PORTS[port];
  const out = [];
  const add = (name, result, text, blocking) => out.push({ name, result, text, blocking });
  const isListed = f.listed || extraListed(p, port);
  add("Listed area (JWLA-032)", isListed ? "fail" : "pass", extraListed(p, port) ? "listed by JWLA-033 on 3 Mar (after the decision time)" : isListed ? "inside waters listed on 1 Mar" : "not listed on 1 Mar", false);
  add("Draught 14.0 m", f.draft, f.draftText || "not published (gap)", f.draft === "fail");
  const reeferConfirmed = (p.reefer_confirmed_ports || []).includes(port);
  const reefer = reeferConfirmed ? "pass" : f.reefer;
  const reeferBlock = p.nReefer > 0 && reefer !== "pass";
  add(`Reefer plugs for ${p.nReefer}`, reefer, reeferConfirmed ? "confirmed by the port agent" : (f.reeferText || "not published (gap)"), reeferBlock);
  const dgText = f.dg === "permit" ? `class 1 needs UAE permit (${p.nDGclass1} boxes of 1.4S)` : "acceptance not published (gap); can keep DG on board";
  add(`Dangerous goods (${p.nDG} boxes)`, f.dg === "permit" ? "unconfirmed" : f.dg, dgText, false);
  let bunkers = f.bunkers;
  let bunkerResult = /yes|barge/.test(f.bunkers) ? "pass" : "unconfirmed";
  if (p.fujairah_bunker_fm && (port === "Fujairah" || port === "Khor Fakkan")) { bunkerResult = "fail"; bunkers = "Fujairah suppliers in force majeure"; }
  add("Bunkers", bunkerResult, bunkers, false);
  const full = p.salalah_full && port === "Salalah";
  add("Operating, yard space", full ? "fail" : "unconfirmed", full ? "yard full" : f.status, full);
  return out;
}

function riskTier(p, dest, listedRoute) {
  // Critical: transit of the strait while a grade A source reports a transit ban and CRITICAL threat.
  if (dest === "Jebel Ali") return { tier: "Critical", why: "transits Hormuz: transit ban reported and threat CRITICAL (JMIC, 28 Feb and 1 Mar); war cover lapses 4 Mar while inside" };
  if (listedRoute && p.links_us_uk_il && dest !== "Jeddah") return { tier: "Critical", why: "enters listed Gulf of Oman waters with US, UK or Israeli links (seizure precedent: MSC Aries, 13 Apr 2024)" };
  if (listedRoute) return { tier: "High", why: dest === "Jeddah" ? "crosses the listed Gulf of Aden and Southern Red Sea and calls at the listed Saudi Red Sea coast" : "enters JWC-listed waters where ships were attacked on 1 Mar; war cover being cancelled" };
  if (["Mundra", "Nhava Sheva", "Colombo"].includes(dest)) return { tier: "Low", why: "outside listed areas and outside the reported attack areas" };
  return { tier: "Medium", why: "outside listed areas but inside the UKMTO advisory area (North Arabian Sea)" };
}

// Fuel check with reserve. If short, the hold option may plan a refuel stop at the nearest bunker port outside listed waters
// that the ship can reach without touching the reserve; for every other option a shortfall blocks the option.
function fuelCheck(p, d, from, sailNm, holdDays, allowRefuel = true) {
  const need = days(sailNm + p.position_error_nm, p.speed_kn) * d.burn + holdDays * p.burn_hold;
  const margin = p.rob_t - need - p.reserve_t;
  let refuel = null;
  const usable = p.rob_t - p.reserve_t;
  if (margin < 0 && allowRefuel) {
    // A refuel stop counts only if the ship can reach it from where it is without touching the reserve.
    const opts = BUNKER_PORTS_OUTSIDE_LISTED
      .filter((b) => ROUTES[from] && ROUTES[from][b] && !(p.bunker_unavailable_ports || []).includes(b) && !extraListed(p, b))
      .map((b) => ({ port: b, nm: ROUTES[from][b][0] }))
      .filter((b) => days(b.nm + p.position_error_nm, p.speed_kn) * d.burn <= usable)
      .sort((a, b) => a.nm - b.nm);
    if (opts.length) refuel = { port: opts[0].port, detour_nm: 2 * opts[0].nm, extra_t: days(2 * opts[0].nm, p.speed_kn) * d.burn };
  }
  return { need_t: r1(need), margin_t: r1(margin), ok: margin >= 0, refuel, max_hold_days: r1(Math.max(0, (usable - days(sailNm + p.position_error_nm, p.speed_kn) * d.burn) / p.burn_hold)) };
}

function costBlock(p, d, lines) {
  // lines: {key: [amount, payer]} where payer is "carrier" | "cargo" | "eov" (cargo if EoV invoked, else carrier)
  let carrier = 0, cargo = 0;
  const out = {};
  for (const [k, [amt, payer]] of Object.entries(lines)) {
    const who = payer === "eov" ? (p.eov_invoked ? "cargo" : "carrier") : payer;
    out[k] = { usd: r0(amt), payer: who };
    if (who === "carrier") carrier += amt; else cargo += amt;
  }
  return { lines: out, carrier: r0(carrier), cargo: r0(cargo) };
}

function finalize(p, d, o, plan, warR) {
  // Two totals: at the low and the high war-risk rate. Ranking uses the high rate (conservative).
  const lines = o.costLines;
  const base = costBlock(p, d, lines);
  const warPayer = "carrier";
  o.cost = {
    lines: base.lines,
    war_risk: { low: r0(warR.low), high: r0(warR.high), blocks: warR.blocks, payer: warPayer },
    carrier_low: r0(base.carrier + warR.low), carrier_high: r0(base.carrier + warR.high),
    cargo: base.cargo,
    total_low: r0(base.carrier + base.cargo + warR.low), total_high: r0(base.carrier + base.cargo + warR.high),
    surcharge_transfer: r0(d.surcharge),
  };
  delete o.costLines;
  return o;
}

export function buildOptions(p) {
  const d = derived(p);
  const plan = planOf(p, d);
  const from = p.position;
  const R = ROUTES[from];
  const opts = [];

  // CONTINUE: through the strait to Jebel Ali. If the strait stays shut, the ship is trapped inside.
  {
    const [nm, listed] = R["Jebel Ali"];
    const sail = days(nm, p.speed_kn);
    const idle = Math.max(0, p.closure_days - sail - p.port_days);
    const blocks = Math.ceil(Math.max(p.closure_days, sail + p.port_days) / 7);
    const fuel = fuelCheck(p, d, from, nm, idle, false);
    const o = { option: "continue", label: "Continue to Jebel Ali", dest: "Jebel Ali", route: `${from} to Jebel Ali through the strait, ${nm} nm`,
      nm, sail_days: r2(sail), hold_days: 0, extra_ship_days: r2(sail + idle - plan.sail_days), cargo_delay_days: 0,
      fuel: { ...fuel, note: `${r1(sail * d.burn)} t to Jebel Ali, then ${r1(idle * p.burn_hold)} t at anchor while trapped ${r1(idle)} days; Jebel Ali bunker supply unconfirmed` },
      risk: riskTier(p, "Jebel Ali", listed), checks: portChecks(p, "Jebel Ali"),
      costLines: { ship_time: [(sail + idle - plan.sail_days) * p.hire_per_day, "carrier"],
                   fuel: [(sail * d.burn + idle * p.burn_hold - plan.fuel_t) * p.fuel_price, "carrier"] } };
    opts.push(finalize(p, d, o, plan, warRisk(p, d, listed, blocks)));
  }

  // HOLD (terminal): hold until the strait reopens, then continue. Hold in place if outside listed waters, else move to H1.
  {
    const holdAt = POSITIONS[from].inListed ? "H1" : from;
    const toHold = holdAt === from ? 0 : R["H1"][0];
    const fromHold = holdAt === from ? R["Jebel Ali"][0] : ROUTES.H1["Jebel Ali"][0];
    const sail = days(toHold + fromHold, p.speed_kn);
    const holdDays = Math.max(0, p.closure_days - days(toHold, p.speed_kn));
    let fuel = fuelCheck(p, d, holdAt, toHold + fromHold, holdDays);
    const refuelExtra_t = fuel.refuel ? fuel.refuel.extra_t : 0;
    const extraShip = sail + holdDays - plan.sail_days;
    const o = { option: "hold", label: `Hold ${holdAt === from ? "position" : "at H1"} until the strait reopens`, dest: "Jebel Ali",
      route: `${holdAt === from ? "hold at " + from : from + " to H1, hold"} ${r0(holdDays)} days (planning assumption), then ${fromHold} nm to Jebel Ali`,
      nm: toHold + fromHold, sail_days: r2(sail), hold_days: r1(holdDays), extra_ship_days: r2(extraShip), cargo_delay_days: r2(extraShip),
      fuel: { ...fuel, note: fuel.ok ? "enough fuel, reserve kept" : `reserve reached after ${fuel.max_hold_days} days of holding; refuel at ${fuel.refuel ? fuel.refuel.port : "none in reach"} (${fuel.refuel ? r0(fuel.refuel.detour_nm) : "-"} nm round trip)` },
      risk: { tier: "Medium", why: "outside listed areas; the strait must still be crossed once it reopens" },
      checks: [],
      reefer_flag: extraShip > p.reefer_max_delay_days,
      costLines: { ship_time: [extraShip * p.hire_per_day, "carrier"],
                   fuel: [(sail * d.burn + holdDays * p.burn_hold + refuelExtra_t - plan.fuel_t) * p.fuel_price, "carrier"],
                   inventory: [extraShip * d.carry_per_day, "cargo"] } };
    opts.push(finalize(p, d, o, plan, warRisk(p, d, true, 1)));
  }

  // DIVERT: each alternate port; onward by road to the consignees near Jebel Ali.
  for (const port of ["Khor Fakkan", "Fujairah", "Sohar", "Duqm", "Salalah"]) {
    if (!R[port]) continue;
    const nm = R[port][0];
    const listed = routeListed(p, from, port);
    const sail = days(nm, p.speed_kn);
    const on = onward(p, d, port);
    const fuel = fuelCheck(p, d, from, nm, 0, false);
    const delay = sail - plan.sail_days + on.wait_avg + on.road_days;
    const o = { option: "divert", label: `Divert to ${port}`, dest: port, route: `${from} to ${port}, ${nm} nm; truck ${r0(on.road_km)} km to Jebel Ali`,
      nm, sail_days: r2(sail), sail_days_exact: sail, hold_days: 0, extra_ship_days: r2(sail - plan.sail_days), cargo_delay_days: r2(delay),
      fuel: { ...fuel, note: fuel.ok ? `refuel at ${port}: ${PORTS[port].bunkers}` : "short of fuel" },
      risk: riskTier(p, port, listedForRisk(p, port, listed)), checks: portChecks(p, port), onward: on,
      reefer_flag: delay > p.reefer_max_delay_days,
      costLines: { ship_time: [(sail - plan.sail_days) * p.hire_per_day, "carrier"],
                   fuel: [(sail * d.burn - plan.fuel_t) * p.fuel_price, "carrier"],
                   trucking: [on.trucking, "eov"], storage: [on.storage, "eov"], reefer_power: [on.reefer_power, "eov"],
                   inventory: [delay * d.carry_per_day, "cargo"] } };
    opts.push(finalize(p, d, o, plan, warRisk(p, d, listed, 1)));
  }

  // REROUTE: there is no sea route into the Gulf that avoids Hormuz; the named reroute is the Red Sea landbridge via Jeddah.
  if (R["Jeddah"]) {
    const [nm, listed] = R["Jeddah"];
    const sail = days(nm, p.speed_kn);
    const on = onward(p, d, "Jeddah");
    const fuel = fuelCheck(p, d, from, nm, 0, false);
    const delay = sail - plan.sail_days + on.wait_avg + on.road_days;
    const o = { option: "reroute", label: "Reroute: Red Sea landbridge via Jeddah", dest: "Jeddah",
      route: `${from} via Gulf of Aden and Bab el-Mandeb to Jeddah, ${nm} nm; truck ${r0(on.road_km)} km across Saudi Arabia`,
      nm, sail_days: r2(sail), hold_days: 0, extra_ship_days: r2(sail - plan.sail_days), cargo_delay_days: r2(delay),
      fuel: { ...fuel, note: fuel.ok ? "enough fuel, reserve kept" : "short of fuel" },
      risk: riskTier(p, "Jeddah", listed), checks: portChecks(p, "Jeddah"), onward: on,
      reefer_flag: delay > p.reefer_max_delay_days,
      costLines: { ship_time: [(sail - plan.sail_days) * p.hire_per_day, "carrier"],
                   fuel: [(sail * d.burn - plan.fuel_t) * p.fuel_price, "carrier"],
                   trucking: [on.trucking, "eov"], storage: [on.storage, "eov"], reefer_power: [on.reefer_power, "eov"],
                   inventory: [delay * d.carry_per_day, "cargo"] } };
    opts.push(finalize(p, d, o, plan, warRisk(p, d, listed, 1)));
  }

  // TURN BACK: east to an Indian or Sri Lankan port; cargo stored until the strait reopens, then relayed.
  for (const port of ["Mundra", "Nhava Sheva", "Colombo"]) {
    const nm = R[port][0];
    const listed = routeListed(p, from, port);
    const sail = days(nm, p.speed_kn);
    const fuel = fuelCheck(p, d, from, nm, 0, false);
    const wait = Math.max(0, p.closure_days - sail);
    const relay = days(RELAY_TO_JEBEL_ALI_NM[port], p.speed_kn);
    const delay = sail + wait + relay - plan.sail_days;
    const o = { option: "turn_back", label: `Turn back to ${port}`, dest: port,
      route: `${from} to ${port}, ${nm} nm; store ${r0(wait)} days, then relay ${RELAY_TO_JEBEL_ALI_NM[port]} nm to Jebel Ali`,
      nm, sail_days: r2(sail), hold_days: 0, extra_ship_days: r2(sail - plan.sail_days), cargo_delay_days: r2(delay),
      fuel: { ...fuel, note: fuel.ok ? "enough fuel, reserve kept" : "short of fuel" },
      risk: riskTier(p, port, listedForRisk(p, port, listed)), checks: portChecks(p, port),
      reefer_flag: delay > p.reefer_max_delay_days,
      costLines: { ship_time: [(sail - plan.sail_days) * p.hire_per_day, "carrier"],
                   fuel: [(sail * d.burn - plan.fuel_t) * p.fuel_price, "carrier"],
                   handling: [d.boxes * 2 * p.handling_per_move, "eov"],
                   storage: [d.teu * Math.max(0, wait - p.free_storage_days) * p.turnback_storage_per_teu_day, "eov"],
                   reefer_power: [p.nReefer * wait * p.reefer_power_per_day, "eov"],
                   relay: [d.teu * p.relay_per_teu, "eov"],
                   inventory: [delay * d.carry_per_day, "cargo"] } };
    opts.push(finalize(p, d, o, plan, warRisk(p, d, listed, listed ? 1 : 0)));
  }

  // Recommendable = not Critical, High only with CSO sign-off, fuel ok (or a refuel stop exists), no blocking port check.
  for (const o of opts) {
    const reasons = [];
    if (o.risk.tier === "Critical") reasons.push("Critical risk");
    if (o.risk.tier === "High" && !p.cso_accepts_high_risk) reasons.push("High risk without CSO sign-off");
    if (!o.fuel.ok && !o.fuel.refuel) reasons.push("fuel below reserve and no refuel stop in reach");
    for (const c of o.checks) if (c.blocking) reasons.push(`${c.name}: ${c.result === "fail" ? c.text : "not confirmed"}`);
    o.recommendable = reasons.length === 0;
    o.blocked_by = reasons;
    o.confirm = o.checks.filter((c) => !c.blocking && c.result === "unconfirmed").map((c) => `${c.name}: ${c.text}`);
  }
  return { opts, d, plan };
}

const ORDER = ["continue", "hold", "divert", "reroute", "turn_back"];

export function computeCard(input = {}) {
  const p = { ...DEFAULTS, ...input };
  const { opts, d, plan } = buildOptions(p);
  // Best candidate per card column: recommendable first, then lowest total at the high war-risk rate.
  const best = {};
  for (const key of ORDER) {
    const cands = opts.filter((o) => o.option === key)
      .sort((a, b) => (b.recommendable - a.recommendable) || (a.cost.total_high - b.cost.total_high));
    best[key] = cands[0];
  }
  const ranked = opts.filter((o) => o.recommendable).sort((a, b) => a.cost.total_high - b.cost.total_high);
  const pick = ranked[0] || null;

  // Two-step plan: an unplanned call needs a confirmed berth and cargo acceptance; hold safely while that happens.
  const steps = [];
  let planTotal = null;
  const holdAt = POSITIONS[p.position].inListed ? "H1" : p.position;
  // The hold window also burns fuel, so the whole plan (hold, then the pick's leg) must keep the reserve.
  // A ship inside listed waters holds at H1, so its leg to the pick then runs via H1. If fuel allows no hold, go direct.
  const reviewDays = p.review_hours / 24;
  let holdWindowDays = 0;
  let planFuel = null;
  let needsConfirm = false;
  if (pick && pick.option === "hold") {
    planFuel = { need_t: pick.fuel.need_t, margin_t: pick.fuel.margin_t, hold_hours: 0, limited_by_fuel: false,
      refuel: pick.fuel.refuel ? pick.fuel.refuel.port : null };
  } else if (pick) {
    const wantsHold = ["divert", "reroute", "turn_back"].includes(pick.option) && !p.port_confirmed;
    let viaNm = pick.nm;
    if (wantsHold && holdAt !== p.position && ROUTES.H1[pick.dest]) viaNm = ROUTES[p.position]["H1"][0] + ROUTES.H1[pick.dest][0];
    const viaFuel = days(viaNm + p.position_error_nm, p.speed_kn) * d.burn;
    if (wantsHold) holdWindowDays = Math.min(reviewDays, Math.max(0, p.rob_t - p.reserve_t - viaFuel) / p.burn_hold);
    needsConfirm = wantsHold && holdWindowDays * 24 >= 1;
    if (!needsConfirm) holdWindowDays = 0;
    const need = (needsConfirm ? viaFuel : days(pick.nm + p.position_error_nm, p.speed_kn) * d.burn) + holdWindowDays * p.burn_hold;
    planFuel = { need_t: r1(need), margin_t: r1(p.rob_t - need - p.reserve_t), hold_hours: r0(holdWindowDays * 24),
      limited_by_fuel: wantsHold && holdWindowDays < reviewDays, refuel: null };
  }
  const holdHours = r0(holdWindowDays * 24);
  const holdWindowCost = holdWindowDays * d.hold_per_day;
  if (pick) {
    if (needsConfirm) {
      steps.push({ step: 1, option: "hold", text: `Hold ${holdAt === p.position ? "position at " + holdAt : "at H1"}, outside listed waters, for up to ${holdHours} h${holdHours < p.review_hours ? " (fuel limit)" : ""} while ${pick.dest} confirms berth, reefer plugs and cargo acceptance`,
        cost_usd: r0(holdWindowCost) });
      steps.push({ step: 2, option: pick.option, text: `${pick.label} unless a grade A source reports the strait reopened`, cost_usd: pick.cost.total_high });
      planTotal = r0(holdWindowCost + pick.cost.total_high);
    } else {
      steps.push({ step: 1, option: pick.option, text: pick.label, cost_usd: pick.cost.total_high });
      planTotal = pick.cost.total_high;
    }
  } else {
    steps.push({ step: 1, option: "hold", text: `No option passes the gates: hold ${holdAt === p.position ? "position" : "at H1"} and escalate to the CSO and master`, cost_usd: r0(reviewDays * d.hold_per_day) });
  }
  // Break-even: how long a closure must last before holding costs more than the pick.
  const breakeven_days = pick && pick.option !== "hold" ? r1(pick.cost.total_high / d.hold_per_day) : null;
  // Cheaper options that are blocked, and what they would save.
  const cheaperBlocked = pick ? opts.filter((o) => !o.recommendable && o.cost.total_high < pick.cost.total_high)
    .map((o) => ({ label: o.label, saves_usd: r0(pick.cost.total_high - o.cost.total_high), blocked_by: o.blocked_by })) : [];

  // Timeline in UTC from the decision time.
  const t0 = Date.parse(DECISION_TIME);
  const iso = (dd) => { const t = new Date(Math.round((t0 + dd * 86400000) / 60000) * 60000).toISOString(); return t.slice(0, 10) + " " + t.slice(11, 16) + " UTC"; };
  const timeline = {
    card_issued: iso(0), backup_approver_after: iso(2 / 24), decision_deadline: iso(6 / 24),
    hold_until: steps.length === 2 ? iso(holdWindowDays) : null,
    eta_pick: pick ? iso((steps.length === 2 ? holdWindowDays : 0) + (pick.sail_days_exact ?? pick.nm / (p.speed_kn * 24))) : null,
    original_eta_jebel_ali: iso(plan.sail_days),
  };
  return { model_version: MODEL_VERSION, decision_time: DECISION_TIME, inputs: p,
    derived: { teu: d.teu, boxes: d.boxes, cargo_value: r0(d.cargo_value), carry_per_day: r0(d.carry_per_day),
               hold_per_day: r0(d.hold_per_day), surcharge_transfer: r0(d.surcharge), burn: d.burn,
               plan_nm: plan.nm, plan_sail_days: r2(plan.sail_days), plan_fuel_t: r1(plan.fuel_t),
               war_block_low: r0(d.war_block(p.war_rate_low)), war_block_high: r0(d.war_block(p.war_rate_high)) },
    event: EVENT, options: opts, best, ranked: ranked.map((o) => o.label), pick: pick ? pick.label : null, plan_fuel: planFuel,
    pick_option: pick ? pick.option : null, steps, plan_total_usd: planTotal, breakeven_days, cheaper_blocked: cheaperBlocked, timeline };
}

// ---------------------------------------------------------------------------------------------
// 4. Sensitivity: the three inputs that move the recommendable options' costs most, each +/-20%.
// ---------------------------------------------------------------------------------------------
export const SENSITIVITY_CANDIDATES = {
  closure_days: ["closure_days"], trucking_rates: ["truck_20_per_km", "truck_40_per_km", "truck_fixed_per_box"],
  cargo_value: ["value_per_teu", "value_per_reefer"], hire_per_day: ["hire_per_day"], fuel_price: ["fuel_price"],
  war_rates: ["war_rate_low", "war_rate_high"], clearance_per_day: ["clearance_per_day"], road_circuity: ["road_circuity"],
};
export function rankAll(card) {
  // Every option, cheapest first at the high war-risk rate; blocked ones marked.
  return card.options.slice().sort((a, b) => a.cost.total_high - b.cost.total_high)
    .map((o) => `${o.label} ${(o.cost.total_high / 1e6).toFixed(2)}M${o.recommendable ? "" : " (blocked)"}`);
}
export function sensitivity(input = {}) {
  const p = { ...DEFAULTS, ...input };
  const base = computeCard(p);
  const baseCosts = Object.fromEntries(base.options.filter((o) => o.recommendable).map((o) => [o.label, o.cost.total_high]));
  const flex = (keys, f) => { const q = { ...p }; for (const k of keys) q[k] = p[k] * f; return q; };
  const impact = [];
  for (const [name, keys] of Object.entries(SENSITIVITY_CANDIDATES)) {
    let maxDelta = 0;
    for (const f of [0.8, 1.2]) {
      const c = computeCard(flex(keys, f));
      for (const o of c.options) if (o.label in baseCosts) maxDelta = Math.max(maxDelta, Math.abs(o.cost.total_high - baseCosts[o.label]));
    }
    impact.push({ name, keys, max_delta_usd: r0(maxDelta) });
  }
  impact.sort((a, b) => b.max_delta_usd - a.max_delta_usd);
  const top3 = impact.slice(0, 3).map((x) => {
    const runs = {};
    for (const [tag, f] of [["minus20", 0.8], ["plus20", 1.2]]) {
      const c = computeCard(flex(x.keys, f));
      runs[tag] = { pick: c.pick, ranking: rankAll(c) };
    }
    return { ...x, ...runs };
  });
  return { base_pick: base.pick, base_ranking: rankAll(base), all_inputs: impact, top3 };
}

// ---------------------------------------------------------------------------------------------
// 5. Replay scoring against answer_key.csv (only rows marked "scoring only").
// ---------------------------------------------------------------------------------------------
export const ANSWER_KEY_SCORED = [
  { id: "AK08", option: "turn_back", who: "several carriers, at least 15 ships", grade: "C", date: "2026-02-28 (reported 2 Mar)" },
  { id: "AK09", option: "hold", who: "COSCO, ships in the Gulf", grade: "C", date: "2026-03-02" },
  { id: "AK11", option: "divert", who: "MSC End of Voyage, next safe port", grade: "B", date: "2026-03-03" },
  { id: "AK12", option: "divert", who: "CMA CGM, contingency ports (Fujairah or Khor Fakkan, inferred)", grade: "B", date: "2026-03-03" },
  { id: "AK13", option: "hold", who: "16 ships holding outside the strait (Kpler)", grade: "C", date: "2026-03-04" },
  { id: "AK14", option: "divert", who: "43 ships diverted (Kpler)", grade: "C", date: "2026-03-04" },
  { id: "AK17", option: "divert", who: "MSC, 15 of 18 Gulf-service ships (Kpler)", grade: "C", date: "2026-03-04" },
  { id: "AK18", option: "hold", who: "Hapag-Lloyd LISBON EXPRESS holding (Kpler)", grade: "C", date: "2026-03-04" },
];
export function scoreReplay(steps, key = ANSWER_KEY_SCORED) {
  const split = {};
  for (const o of ORDER) split[o] = key.filter((r) => r.option === o).length;
  const perStep = steps.map((s) => {
    const rows = key.filter((r) => r.option === s.option);
    return { step: s.step, option: s.option, match: rows.length > 0, matched_rows: rows.map((r) => r.id), share: `${rows.length} of ${key.length}` };
  });
  return { scored_rows: key.length, split, per_step: perStep, steps_matched: perStep.filter((x) => x.match).length };
}
