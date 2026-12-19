# pipeline/ (owner: Dr Bright; built by Usman while Dr Bright has no power)

Turns the research data into the JSON the card page reads. Python standard library only.

| File | Job | Output |
|---|---|---|
| `registry.json` | Publisher to grade (A, B, C, U), each publisher's own HTTPS domains, and the hosts that carry copies | read by the scripts |
| `grader.py` | Grades a source by its publisher and domain; `python pipeline/grader.py` reports rows whose grade differs from the CSV | used by the others |
| `replay_filter.py` | Keeps only rows public by the decision time and marked `input`; applies the alert rule; flags look-ahead, weak sources, date conflicts and grade mismatches | `data/out/events.json` |
| `extractor.py` | Keyword rules for `threat_type` and `area`; `python pipeline/extractor.py` shows the words that decided each row | used by the filter |
| `build_ports.py` | Port facts plus each port's status as known at the decision time; flags stale status | `data/out/ports.json` |
| `export_sources.py` | The registry as the page shows it; only grade A can raise an alert | `data/out/sources.json` |
| `run_all.py` | Runs the filter, the ports builder and the sources export in order | all three files |
| `common.py` | Paths, the decision time, CSV row ids, JSON writing | used by the others |
| `watcher.py` | Not built (step B6, the first thing the team plan cuts) | |

Refresh everything: `python pipeline/run_all.py` from the repo root, then `sh scripts/test_all.sh`. The tests fail if a
committed file in `data/out/` no longer matches what the code builds. Shapes are in `docs/INTERFACES.md`.

The numbers that prove the filter is right: 16 of 65 timeline rows (T01 to T07 and T10 to T18), 13 of 25 port status
rows and 15 of 43 cost rows. The alert is JMIC Update 001 (T10, grade A) confirmed by MSC's shelter order (T12) and
Maersk's suspension of Hormuz crossings (T14), both grade B and dated 1 March.
