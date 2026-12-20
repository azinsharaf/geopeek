#!/usr/bin/env bash
# Run the TUI in Textual dev mode on sample_data/.
# Start `textual console` in another terminal to see logs and print() output.
set -euo pipefail
cd "$(dirname "$0")"
TEXTUAL=debug,devtools python -m geopeek browse sample_data
