#!/usr/bin/env bash
# Session start for a KMG harness project. Run it first; it shows where the last session stopped and whether the base still works.
# Add the project's own bring-up (containers, database, seed) BELOW the marker, one command per line, and stop on the first failure.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
KMG="${KMG_SKILL_DIR:-$HOME/kmg-agent-skill}/scripts/kmg.py"
[ -f "$KMG" ] || { echo "kmg.py not found: set KMG_SKILL_DIR to the kmg-agent-skill folder" >&2; exit 2; }
git status --short
python3 "$KMG" harness status
python3 "$KMG" harness next
# --- project bring-up below this line ---
