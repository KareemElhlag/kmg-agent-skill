<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->

# kmg-agent-skill: Deliverable Summary (v2.5.0)

**Owner:** Karim-(KaReem Elhlag)-Abdelhady

## What changed in 2.5.0
- **Fixed:** version drift (single `VERSION` file), validator (dynamic version, checks git-tracked local files),
  `check-env` (only evaluates containers listed in `runtime.services`, lazy binary scan, no false FAIL for databases), `smart-search`
  (total output cap), `kmg.py certify` (evidence-bound Senior Monitor engine, `scripts/certify.ps1`; the existing `senior-monitor.ps1` mechanical pre-check is kept), real paths and unreproducible measurements removed.
- **New:** `ONBOARDING.md` + `kmg.py onboard` (ask, place, derive rules), `kmg.py verify` (reads code: layers, cross-module, code rules,
  secrets, config, migrations, + build/test/format/vulnerabilities with `--full`), `REQUEST_LIFECYCLE.md` + `kmg.py request` (R0 to R9 gates),
  `kmg.py certify` (Senior Monitor bound to the current tree), CI and pre-commit templates.

- **Workflows:** `create-feature` and `update-feature` kinds (`FEATURE_WORKFLOWS.md`): plan.md with required sections and user approval, review.md, mandatory documentation stage (R8) with build-log entry; lifecycle is now R0 to R10.
- **IClock:** rule `no-direct-clock` (Now/UtcNow/Today) and `no-timeprovider-outside-clock`; applied to the SouqSharm code base (5 files).

## Files
| File | Role |
|---|---|
| `SKILL.md` | Lean entry point: onboarding check, loop, budgets, non-negotiables, routing |
| `ONBOARDING.md`, `REQUEST_LIFECYCLE.md`, `FEATURE_WORKFLOWS.md`, `CHECKS.md` | Operating documents |
| `PLAYBOOK.md`, `QUALITY_GATES.md`, `PERFORMANCE.md`, `NETWORK_AND_JOBS.md`, `SERVICE_EXTRACTION_PLAYBOOK.md` | Reference rules |
| `MULTI_AGENT_ORCHESTRATION.md`, `SENIOR_MONITOR.md`, `roles/*.md` | Council, certification rubric, six roles |
| `templates/*` | structure, business, workflow, feature-review, ci-dotnet.yml, pre-commit.sh |
| `scripts/kmg.py`, `scripts/kmg/*.py`, `scripts/kmg.ps1` | The engine (onboard, verify, request, certify, status) |
| `scripts/check-env.ps1`, `smart-search.ps1`, `read-blueprints.ps1`, `init-temp.*`, `run-task-pipeline.ps1`, `senior-monitor.ps1`, `validate-quality-gates.ps1` | PowerShell helpers |
| `project.config.example`, `field-lessons.example`, `.gitignore`, `agents/openai.yaml` | Local-layer templates and agent config |

## Verification performed
- Engine run against a copy of the SouqSharm repository: onboarding detected 16 projects, the `Identity` module, 14 documents; `verify` found a real
  finding (direct `DateTimeOffset.UtcNow` in a key id) and two rule mis-calibrations that were corrected.
- Full lifecycle R0 to R9 exercised including refusals: stage jump, missing class, hard-trigger scope, scope creep, stale verification after an edit,
  BLOCKED toolchain (no dotnet), missing closing report. Build/test steps were exercised with a stub `dotnet`, not the real SDK.
- PowerShell files were not executed in this environment (no `pwsh`): review before relying on them.
