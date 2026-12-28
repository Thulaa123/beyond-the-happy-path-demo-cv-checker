#!/usr/bin/env bash
# Lab 3. Usage: ./scripts/ask.sh "Score CV01 and give me the top three fixes"
# With your own CV: ./scripts/ask.sh --file my-cv.pdf
# A path is read from the folder where you run this.
set -euo pipefail
HERE="$PWD"
source "$(dirname "$0")/env.sh"
CLIENT="$PWD/scripts/client.py"; cd "$HERE"
python3 "$CLIENT" "$@"
