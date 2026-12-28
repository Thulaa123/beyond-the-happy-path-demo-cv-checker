#!/usr/bin/env bash
# Testing part. Five questions, with your token.
set -euo pipefail
source "$(dirname "$0")/env.sh"
python3 scripts/smoke.py
