#!/usr/bin/env bash
# Shows why sessions get lost when Cloud Run adds a second instance.
# Starts two local copies that keep sessions in memory, like Cloud Run. No cloud, no cost.
set -euo pipefail
source "$(dirname "$0")/env.sh"
export MODEL=fake
PIDS=(); trap 'kill "${PIDS[@]}" 2>/dev/null || true' EXIT
for port in 8101 8102; do
  adk api_server --port $port --session_service_uri memory:// . >/dev/null 2>&1 & PIDS+=($!)
done
for port in 8101 8102; do
  for _ in $(seq 40); do curl -sf localhost:$port/list-apps >/dev/null && break; sleep 0.5; done
done
json='Content-Type: application/json'
body='{"app_name":"cv_checker","user_id":"me","session_id":"s1","new_message":{"role":"user","parts":[{"text":"Score CV01"}]}}'
echo "1. Create session s1 on copy A"
curl -s -o /dev/null -w '   HTTP %{http_code}\n' -X POST -H "$json" -d '{}' localhost:8101/apps/cv_checker/users/me/sessions/s1
echo "2. Ask copy A, same session"
curl -s -o /dev/null -w '   HTTP %{http_code}\n' -X POST -H "$json" -d "$body" localhost:8101/run
echo "3. Ask copy B, same session"
curl -s -w '   HTTP %{http_code}\n' -X POST -H "$json" -d "$body" localhost:8102/run
