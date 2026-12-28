#!/usr/bin/env bash
# Opens the private chat page on your computer, with your own Google login.
# Needs a deployment made with WITH_UI=1.
set -euo pipefail
source "$(dirname "$0")/env.sh"
echo "Open http://localhost:8080 in your browser. Press Ctrl+C to stop."
gcloud run services proxy "$SERVICE" --region "$REGION" --project "$PROJECT" --port 8080
