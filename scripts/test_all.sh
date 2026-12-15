#!/bin/sh
# Runs every test suite that exists. Run it before each push:  sh scripts/test_all.sh
set -e
cd "$(dirname "$0")/.."
PY=python3; command -v $PY >/dev/null 2>&1 || PY=python
echo "== model (golden test and safety properties)"
node model/test_card_model.mjs
for lane in pipeline service; do
  if ls $lane/tests/test_*.py >/dev/null 2>&1; then
    echo "== $lane"
    $PY -m unittest discover -s $lane/tests -t $lane
  fi
done
for f in web/*.test.mjs eval/*.test.mjs; do
  [ -e "$f" ] || continue
  echo "== $f"
  node "$f"
done
echo "All tests passed."
