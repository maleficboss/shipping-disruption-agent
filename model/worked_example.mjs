// worked_example.mjs: prints the worked example's golden summary.
// Remake the golden file only when the model changes on purpose:
//   node model/worked_example.mjs > model/worked_example_expected.json
import { goldenSummary } from "./golden_summary.js";
process.stdout.write(JSON.stringify(goldenSummary(), null, 1) + "\n");
