#!/usr/bin/env bash
# Created By: Karim-(KaReem Elhlag)-Abdelhady
# Install: cp templates/pre-commit.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# Blocks commits that break layers, code rules or secrets (static checks only: fast).
exec python3 "$(git rev-parse --show-toplevel)/docs/kmg-agent-skill/scripts/kmg.py" verify
