#!/usr/bin/env bash
# Lab 0. Checks and prepares everything. Safe to run again.
set -uo pipefail
source "$(dirname "$0")/env.sh"
echo "Project: ${PROJECT:-none}   Region: $REGION   Model: $MODEL"

if [ -z "$PROJECT" ] || [ "$PROJECT" = "(unset)" ] || [ "$PROJECT" = "YOUR_PROJECT_ID" ]; then
  echo; echo "Your projects:"; gcloud projects list --format='table(projectId, name)' 2>/dev/null
  echo; fail "No project selected" "Copy an ID from the list, then run: export PROJECT=THE_ID && gcloud config set project \$PROJECT"
fi
CURRENT=$(gcloud config get-value project 2>/dev/null)
[ "$CURRENT" = "$PROJECT" ] || gcloud config set project "$PROJECT" --quiet >/dev/null 2>&1
NUMBER=$(gcloud projects describe "$PROJECT" --format='value(projectNumber)' 2>/dev/null) \
  || fail "Cannot read project $PROJECT" "Check the ID, and that you are signed in as its owner."
ok "project found"

[ "$(gcloud billing projects describe "$PROJECT" --format='value(billingEnabled)' 2>/dev/null)" = "True" ] \
  || fail "Billing is not linked" "Claim your credit, link billing, then run this again."
ok "billing linked"

gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  aiplatform.googleapis.com cloudtrace.googleapis.com telemetry.googleapis.com --project "$PROJECT" --quiet \
  || fail "Could not enable the APIs" "Wait one minute and run this again."
ok "APIs enabled"

gcloud iam service-accounts describe "$RUNNER" --project "$PROJECT" >/dev/null 2>&1 \
  || gcloud iam service-accounts create agent-runner --display-name "DevFest agent" --project "$PROJECT" --quiet >/dev/null \
  || fail "Could not create the service account" "You need to be an owner of this project."
ok "service account agent-runner"

grant() { # member, role
  for _ in 1 2 3 4 5; do
    gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:$1" --role "$2" \
      --condition=None --quiet >/dev/null 2>&1 && return 0
    sleep 4   # a new service account can take a few seconds to appear
  done
  return 1
}
grant "$RUNNER" roles/aiplatform.user   || fail "Could not grant the Gemini role" "Run this again in one minute."
grant "$RUNNER" roles/cloudtrace.agent  || fail "Could not grant the trace role" "Run this again in one minute."
grant "${NUMBER}-compute@developer.gserviceaccount.com" roles/cloudbuild.builds.builder \
  || fail "Could not grant the build role" "Run this again in one minute."
ok "roles granted"

python3 -m pip install -q -r cv_checker/requirements.txt 2>/dev/null || python3 -m pip install -q --break-system-packages -r cv_checker/requirements.txt \
  || fail "Could not install google-adk" "Try: python3 -m venv .venv && source .venv/bin/activate, then run this again."
ok "$(adk --version 2>/dev/null || echo 'google-adk installed, open a new terminal if adk is not found')"

if grep -qs "^GOOGLE_API_KEY=" cv_checker/.env; then
  ok "kept your cv_checker/.env, it holds an API key for local runs"
else
cat > cv_checker/.env <<EOF
GOOGLE_GENAI_USE_ENTERPRISE=1
GOOGLE_CLOUD_PROJECT=$PROJECT
GOOGLE_CLOUD_LOCATION=global
MODEL=$MODEL
EOF
ok "settings saved in cv_checker/.env"
fi

if [ "$MODEL" != "fake" ]; then
  python3 - <<'PY' || fail "Gemini did not answer" "New project? Wait two minutes and run this again. Or practise with: export MODEL=fake"
import os
from google import genai
c = genai.Client(vertexai=True, project=os.environ["PROJECT"], location="global")
assert c.models.generate_content(model=os.environ["MODEL"], contents="Say OK").candidates
PY
  ok "Gemini answered"
fi
echo "All green. You are ready."
