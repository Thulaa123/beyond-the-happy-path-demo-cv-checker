#!/usr/bin/env bash
# The answer to the last step. Try the command on the page first.
# It lets the page, and nobody else, call your private agent.
set -euo pipefail
source "$(dirname "$0")/env.sh"
gcloud run services add-iam-policy-binding "$SERVICE" --region "$REGION" --project "$PROJECT" \
  --member "serviceAccount:$UI_RUNNER" --role roles/run.invoker
