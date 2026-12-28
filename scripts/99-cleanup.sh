#!/usr/bin/env bash
# Deletes only what this workshop created. It never deletes the project.
set -uo pipefail
source "$(dirname "$0")/env.sh"
IMAGE="$REGION-docker.pkg.dev/$PROJECT/cloud-run-source-deploy/$SERVICE"
echo "This deletes, in project $PROJECT:"
echo "  - Cloud Run service  $SERVICE ($REGION)"
echo "  - container image    $IMAGE"
echo "  - service account    $RUNNER"
read -r -p "Type yes to continue: " answer
[ "$answer" = "yes" ] || { echo "Nothing deleted."; exit 0; }
gcloud run services delete "$SERVICE" --region "$REGION" --project "$PROJECT" --quiet
gcloud artifacts docker images delete "$IMAGE" --delete-tags --project "$PROJECT" --quiet
gcloud projects remove-iam-policy-binding "$PROJECT" --member "serviceAccount:$RUNNER" --role roles/aiplatform.user --condition=None --quiet >/dev/null
gcloud projects remove-iam-policy-binding "$PROJECT" --member "serviceAccount:$RUNNER" --role roles/cloudtrace.agent --condition=None --quiet >/dev/null
gcloud iam service-accounts delete "$RUNNER" --project "$PROJECT" --quiet
echo "Services still running in $REGION:"; gcloud run services list --region "$REGION" --project "$PROJECT"
