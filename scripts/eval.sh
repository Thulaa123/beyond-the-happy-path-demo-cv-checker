#!/usr/bin/env bash
# Like the command on the slide, plus our own check for invented facts and scores.
# PYTHONPATH is needed: without it ADK cannot find the check and skips it.
set -uo pipefail
source "$(dirname "$0")/env.sh"
OUT=$(PYTHONPATH=. adk eval cv_checker evals/devfest.evalset.json \
  --config_file_path=evals/config-strict.json --num_runs="${RUNS:-5}" 2>&1)
echo "$OUT" | sed -n '/Eval Run Summary/,$p'
if ! grep -q "Eval Run Summary" <<<"$OUT"; then echo "$OUT" | tail -15; exit 1; fi
if grep -q "NOT_EVALUATED" <<<"$OUT"; then echo "WARNING: some checks did not run. Do not trust this result."; exit 1; fi
