#!/usr/bin/env bash
# Lab 2. Deploys the agent, private. CV text stays out of the traces.
set -euo pipefail
source "$(dirname "$0")/env.sh"
adk deploy cloud_run \
  --project="$PROJECT" --region="$REGION" \
  --service_name="$SERVICE" --trace_to_cloud \
  --env GOOGLE_CLOUD_LOCATION=global \
  --env MODEL="$MODEL" \
  --env ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS=false \
  ${FAKE_DELAY_SECONDS:+--env FAKE_DELAY_SECONDS="$FAKE_DELAY_SECONDS"} \
  cv_checker -- \
  --no-allow-unauthenticated \
  --service-account="$RUNNER" \
  --cpu=1 --memory="${MEMORY:-1Gi}" --timeout=120 \
  --concurrency="${CONCURRENCY:-20}" --min-instances=0 --max-instances="${MAX_INSTANCES:-1}" ${EXTRA_FLAGS:-}
echo; echo "Your agent: $(gcloud run services describe "$SERVICE" --region "$REGION" --project "$PROJECT" --format='value(status.url)')"
