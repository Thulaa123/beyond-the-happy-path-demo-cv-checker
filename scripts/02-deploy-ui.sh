#!/usr/bin/env bash
# Lab 4. Deploys the web page as a second Cloud Run service. It does the heavy lifting.
# It does NOT connect the page to your agent. That part is yours: the page tells you how.
set -euo pipefail
source "$(dirname "$0")/env.sh"

URL=$(gcloud run services describe "$SERVICE" --region "$REGION" --project "$PROJECT" --format='value(status.url)' 2>/dev/null) \
  || fail "Your agent is not deployed yet" "Run ./scripts/01-deploy.sh first."
ok "found your agent"

# The page gets its own identity, with no permissions at all.
gcloud iam service-accounts describe "$UI_RUNNER" --project "$PROJECT" >/dev/null 2>&1 \
  || gcloud iam service-accounts create cv-ui-runner --display-name "CV Checker page" --project "$PROJECT" --quiet >/dev/null \
  || fail "Could not create the service account" "You need to be an owner of this project."
for _ in 1 2 3 4 5; do gcloud iam service-accounts describe "$UI_RUNNER" --project "$PROJECT" >/dev/null 2>&1 && break; sleep 3; done
ok "service account cv-ui-runner, with no roles"

# Everyone can load the page, but only people with this code can use it.
CODE=$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')
echo "Building and deploying the page. This takes a few minutes."
gcloud run deploy "$UI_SERVICE" --source ui \
  --project "$PROJECT" --region "$REGION" --quiet \
  --allow-unauthenticated \
  --service-account "$UI_RUNNER" \
  --set-env-vars "AGENT_URL=$URL,ACCESS_CODE=$CODE,PROJECT=$PROJECT,REGION=$REGION,AGENT_SERVICE=$SERVICE,UI_RUNNER=$UI_RUNNER" \
  --cpu 1 --memory 512Mi --timeout 130 --concurrency 20 --min-instances 0 --max-instances 1
PAGE=$(gcloud run services describe "$UI_SERVICE" --region "$REGION" --project "$PROJECT" --format='value(status.url)')
echo
echo "Your page:   $PAGE"
echo "Access code: $CODE"
echo "Or open this private link. Do not share it, it holds your code:"
echo "  $PAGE/#code=$CODE"
echo
echo "Next: open the page and connect it to your agent."
