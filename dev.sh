#!/usr/bin/env bash
# Run the TUI in Textual dev mode on sample_data/.
# Start `textual console` in another terminal to see logs and print() output.
set -euo pipefail
cd "$(dirname "$0")"

# Activate the conda env (conda.sh makes `conda activate` work in scripts).
CONDA_SH="${CONDA_SH:-/opt/miniconda3/etc/profile.d/conda.sh}"
# shellcheck disable=SC1090
source "$CONDA_SH"
conda activate geopeek

TEXTUAL=debug,devtools python -m geopeek browse sample_data
