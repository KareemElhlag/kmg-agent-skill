<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->

# kmg-agent-skill: Deliverable Summary (v2.8.0)

**Owner:** Karim-(KaReem Elhlag)-Abdelhady

## What changed in 2.8.0
- **Team mode:** `TEAM_WORKFLOW.md` and `templates/team.md`. Six role slots (owner, pm, backend, frontend, qa, devops); each stage
  R0 to R10 has an owner and a hand-off (with the old P0 to P11 names alongside); the owner approves the plan and the release;
  nobody reviews or certifies their own work. Each role has a reading set, so it opens a fraction of the documentation.
- **Stack rules:** `STACK_RULES.md`. Which tool for which surface (Next.js only for public pages that need search engines,
  React + Vite for dashboards and internal systems, Flutter for mobile, .NET 8 + EF Core + PostgreSQL), then the specifics of
  each, xUnit and Playwright, CI and Docker. Stated as team decisions, not enforced by `kmg.py`. New CI templates
  `ci-web.yml` and `ci-flutter.yml` with path filters.
- **Leaner entry point:** `SKILL.md` points to the team and stack files; the two Docker failure modes moved to `PLAYBOOK.md` §2
  (rules 7 and 8) and the worktree note moved to `MULTI_AGENT_ORCHESTRATION.md`, so the always-loaded file is shorter.
- Role files (`dotnet`, `frontend`, `flutter`) and `CLEAN_FRONTEND.md` point to their `STACK_RULES.md` sections.

## What changed in 2.7.0
- **Clean frontend code:** `CLEAN_FRONTEND.md`. Section 1 (any stack): one source of truth, drafts apart from saved data, derived
  values computed, small components with layout/behavior/data split, type checks + linter + formatter, runtime validation at the
  boundary, request failure vs invalid input vs render crash. Section 2 (React only): where each kind of state lives, `useX` hooks,
  composition through children/slots, strict TypeScript + ESLint Hooks rules + Prettier, query error states, Error Boundaries per
  section, field-level form errors. A product-screen example maps each value to its home. Linked from `SKILL.md` and the frontend
  and Flutter roles; states and abstraction rules point to `UI_UX_WORKFLOW.md` and `ANTI_SLOP.md` instead of repeating them.

## What changed in 2.6.0
- **Anti-slop, while writing:** `ANTI_SLOP.md` + `kmg.py slop` and `request slop <id>`: 20 rules (code, UI, text) and an English/Arabic
  phrase list, judged on the lines a change adds, before build and tests. R6 refuses slop errors before the toolchain starts; plain
  `verify`, the pre-commit hook and a new commit-msg hook run it too, so it holds when tests are skipped. `verify --full` skips build and
  tests when static or slop errors exist (fail fast). R10 refuses a closing report with filler or unproven claims.
- **UI/UX workflow:** `UI_UX_WORKFLOW.md`, `templates/ui-brief.md` (R4, before UI code) and `ui-review.md` (R7, on the running screen);
  R2/R6 detect UI files; `certify` checks screenshots in `.kmg/temp/ui/<id>/` taken after R5 (policy from onboarding round 4).
- **Plans and reviews:** *Anti-slop design* section in both plan templates, *Anti-slop review* in the review template; non-feature
  requests give `--slop` (and `--ui` when UI changed) at R7.
- **Onboarding:** round 4 (`ui_stack`, `design_tokens`, `ui_evidence`); projects onboarded earlier get the default rules until `onboard --force`.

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
| `ONBOARDING.md`, `TEAM_WORKFLOW.md`, `STACK_RULES.md`, `REQUEST_LIFECYCLE.md`, `FEATURE_WORKFLOWS.md`, `CHECKS.md`, `ANTI_SLOP.md`, `UI_UX_WORKFLOW.md`, `CLEAN_FRONTEND.md` | Operating documents |
| `PLAYBOOK.md`, `QUALITY_GATES.md`, `PERFORMANCE.md`, `NETWORK_AND_JOBS.md`, `SERVICE_EXTRACTION_PLAYBOOK.md` | Reference rules |
| `MULTI_AGENT_ORCHESTRATION.md`, `SENIOR_MONITOR.md`, `roles/*.md` | Council, certification rubric, six roles |
| `templates/*` | structure, business, workflow, feature-review, plan/review templates, ui-brief, ui-review, team.md, ci-dotnet.yml, ci-web.yml, ci-flutter.yml, pre-commit.sh, commit-msg.sh |
| `scripts/kmg.py`, `scripts/kmg/*.py`, `scripts/kmg.ps1` | The engine (onboard, slop, verify, request, certify, status) |
| `scripts/check-env.ps1`, `smart-search.ps1`, `read-blueprints.ps1`, `init-temp.*`, `run-task-pipeline.ps1`, `senior-monitor.ps1`, `validate-quality-gates.ps1` | PowerShell helpers |
| `project.config.example`, `field-lessons.example`, `.gitignore`, `agents/openai.yaml` | Local-layer templates and agent config |

## Verification performed (2.6.0)
- `kmg.py slop` on a fixture repository: 17 seeded slop lines → 12 errors and 5 warnings, one per rule; the token file, a TODO with an owner,
  a claim with its test numbers and a `kmg:allow-slop` line were not flagged. Commit messages: "update" and a generator phrase refused, a specific subject passed.
- Lifecycle on the fixture (create-feature with UI): R2 marked ui and scaffolded the brief; R4 refused until plan.md and ui-brief.md were filled;
  R6 refused 2 slop errors before any toolchain step, then passed after the fix; R7 required ui-review.md; certify reported anti-slop PASS and
  ui-evidence RESIDUE without screenshots, PASS with one. R10 slop check exercised through `judge_text` (certify stops at BLOCKED there: no dotnet).
- `kmg.py slop --all` on the SouqSharm repository (onboarded with 2.5.0, defaults applied): 0 errors, 1 warning (`var data` in HmacOtpHasher.cs).
- Not run: PowerShell scripts, the git hooks installed in a real repository.

## Verification performed (2.5.0)
- Engine run against a copy of the SouqSharm repository: onboarding detected 16 projects, the `Identity` module, 14 documents; `verify` found a real
  finding (direct `DateTimeOffset.UtcNow` in a key id) and two rule mis-calibrations that were corrected.
- Full lifecycle R0 to R9 exercised including refusals: stage jump, missing class, hard-trigger scope, scope creep, stale verification after an edit,
  BLOCKED toolchain (no dotnet), missing closing report. Build/test steps were exercised with a stub `dotnet`, not the real SDK.
- PowerShell files were not executed in this environment (no `pwsh`): review before relying on them.
