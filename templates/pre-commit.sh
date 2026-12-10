#!/usr/bin/env bash
# Created By: Karim-(KaReem Elhlag)-Abdelhady
# Install: cp templates/pre-commit.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# Blocks commits with slop in the staged change, or that break layers, code rules or secrets (static checks only: fast,
# no build or tests). Set KMG_SKILL to the skill folder if it is not vendored under docs/kmg-agent-skill.
exec python3 "${KMG_SKILL:-$(git rev-parse --show-toplevel)/docs/kmg-agent-skill}/scripts/kmg.py" verify
