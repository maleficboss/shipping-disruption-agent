# pipeline/ (owner: Dr Bright)

Turns the research data into the JSON the card page reads, and watches the official sources.

| File | Job | Output |
|---|---|---|
| `registry.json` | Publisher to grade (A, B, C, U) and the allowlisted domains | read by the scripts |
| `grader.py` | Grades a source by its publisher and domain | used by the others |
| `replay_filter.py` | Keeps only rows public by the decision time and marked `input`; flags look-ahead and weak sources; applies the alert rule | `data/out/events.json` |
| `build_ports.py` | Port facts plus each port's status as known at the decision time; flags stale status | `data/out/ports.json` |
| `export_sources.py` (or part of the grader) | The registry as the page shows it | `data/out/sources.json` |
| `watcher.py` | Fetches allowlisted pages, stores each file with URL, fetch time and SHA-256; read-only; alarms on a failed fetch | `pipeline/cache/` (not committed) |

Run everything: `python pipeline/run_all.py` from the repo root. Shapes are in `docs/INTERFACES.md`.
