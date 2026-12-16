# eval/ (owner: justkiki)

Checks that the card is right and honest.

| File | Job |
|---|---|
| `edge_cases.test.mjs` | One test per edge case in the design doc (D10), using the model's switches |
| `evaluate.mjs` | Scores the card's steps against the "scoring only" rows of `answer_key.csv`; writes `eval/report.md` and `eval/report.json` |
| `answer_key.mjs` | Reads `answer_key.csv` and compares it with the model's list; used by `evaluate.mjs` and `answer_key.test.mjs` |
| `answer_key.test.mjs` | Checks the model's built-in answer key matches the CSV |
| `parity.test.mjs` | Checks the numbers quoted in the design doc match what the model computes, and that `data/out/ports.json` agrees with the model's port list |

Run: `sh scripts/test_all.sh` (all suites) or `node eval/evaluate.mjs`.
