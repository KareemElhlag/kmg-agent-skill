#!/usr/bin/env bash
# Created By: Karim-(KaReem Elhlag)-Abdelhady
# Install: cp templates/commit-msg.sh .git/hooks/commit-msg && chmod +x .git/hooks/commit-msg  (set KMG_SKILL to the skill folder)
# Refuses commit subjects that say nothing ("update", "fix", "wip") and filler/generator phrases (ANTI_SLOP.md).
exec python3 "${KMG_SKILL:-$(git rev-parse --show-toplevel)/docs/kmg-agent-skill}/scripts/kmg.py" slop --commit-msg "$1"
