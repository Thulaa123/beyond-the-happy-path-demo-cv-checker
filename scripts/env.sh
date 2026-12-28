# Shared settings. Change a value by exporting it before you run a script.
export PROJECT="${PROJECT:-$(gcloud config get-value project 2>/dev/null)}"
export REGION="${REGION:-asia-south1}"
export SERVICE="${SERVICE:-cv-checker}"
export MODEL="${MODEL:-gemini-3.5-flash-lite}"
export RUNNER="agent-runner@${PROJECT}.iam.gserviceaccount.com"
export PATH="$PATH:$HOME/.local/bin"
export UI_SERVICE="${UI_SERVICE:-$SERVICE-ui}"
export UI_RUNNER="cv-ui-runner@${PROJECT}.iam.gserviceaccount.com"
cd "$(dirname "${BASH_SOURCE[0]}")/.."
ok()   { printf '  \033[32mOK\033[0m    %s\n' "$1"; }
fail() { printf '  \033[31mSTOP\033[0m  %s\n        %s\n' "$1" "$2"; exit 1; }
