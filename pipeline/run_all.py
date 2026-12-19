"""run_all.py: refreshes the pipeline's three files in data/out/ with one command.

Run from the repo root:  python pipeline/run_all.py

In order: the replay filter (events.json), the ports builder (ports.json) and the sources export (sources.json). Each
step prints what it wrote. It stops at the first step that fails and exits with that step's code. Run
sh scripts/test_all.sh afterwards: the tests check the counts (16 of 65, 13 of 25, 15 of 43) and that the committed
files match what the code builds.
"""
from __future__ import annotations

import sys
from pathlib import Path

import build_ports
import export_sources
import replay_filter
from common import OUT, shown

STEPS = [("replay filter", replay_filter.main), ("ports builder", build_ports.main), ("sources export", export_sources.main)]


def main(out: Path = OUT) -> int:
    for name, step in STEPS:
        print(f"== {name}")
        code = step(out)
        if code:
            print(f"{name} failed (exit {code}); later steps not run.")
            return code
    print(f"Done: events.json, ports.json and sources.json in {shown(out)}/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
