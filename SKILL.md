---
name: kmg-agent-skill
description: Evidence-driven engineering workflow for AI agents on real codebases. On first run in a project it asks onboarding questions and stores architecture/workflow/rules in .kmg/; every request then follows lifecycle R0-R10 with scripts that read the code (layers, rules, secrets, build/test) and a fresh-evidence certification before closing. Team mode assigns each stage to a role and gives each role a minimal reading set.
version: 2.8.0
author: Karim-(KaReem Elhlag)-Abdelhady
license: Proprietary - all rights reserved. See README.md.
---

<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->

# KMG Agent Skill

**Principle:** a claim is accepted only against the artifact that can falsify it. "Done", "green", "visible" are claims about a
tree, a test run, or a running service; the scripts read them back mechanically. Where a behavior is not enforced it is labeled a gap.

Invoke: mention `kmg-agent-skill`. Engine: `python <skill>/scripts/kmg.py` (Python 3 stdlib only; `scripts/kmg.ps1` is the Windows shim).

## Step 0: is this project onboarded?
No `.kmg/profile.json` in the repository root: **stop and onboard** (`ONBOARDING.md`). Ask the questions with `AskUserQuestion`,
save the answers, run `kmg.py onboard --answers`. Afterwards read `.kmg/workflow.md` and `.kmg/architecture.md` once per session.

## Team mode
If `.kmg/team.md` exists, you work as one role from it (`pm`, `backend`, `frontend`, `qa`, `devops`). Read `TEAM_WORKFLOW.md`
section 2 for the stages you own and section 3 for your reading set; open other files only when a stage needs them.

## When to load the rest
Load this skill for repository-changing work where a claim must survive audit. Do not load it for isolated content edits,
one-shot scripts, or tasks with no repository footprint. Read only the file the task needs:

| Need | File |
|---|---|
| first run on a project | `ONBOARDING.md` |
| working in a team: who owns each stage, what your role reads | `TEAM_WORKFLOW.md` (your role's section) |
| stack choice and stack specifics: .NET + PostgreSQL, React + Vite, Next.js, Flutter, xUnit, Playwright, CI, Docker | `STACK_RULES.md` (your stack's section) |
| doing a request (any change) | `REQUEST_LIFECYCLE.md` |
| creating or updating a feature (plan, approval, review, documentation) | `FEATURE_WORKFLOWS.md` |
| what the scripts verify | `CHECKS.md` |
| anti-slop: what not to write, judged while writing and before build/tests | `ANTI_SLOP.md` |
| a screen, component, style or UI copy is touched | `UI_UX_WORKFLOW.md` |
| frontend code structure: state ownership, components, tooling, failure handling (React specifics in section 2) | `CLEAN_FRONTEND.md` |
| architecture, EF, money, write-shape, evidence rules | `PLAYBOOK.md` (read the section you touch) |
| severity, complexity, test, release gates | `QUALITY_GATES.md` |
| latency/query/job budgets | `PERFORMANCE.md` |
| HTTP, messaging, retries, outbox, jobs | `NETWORK_AND_JOBS.md` |
| parallel agents | `MULTI_AGENT_ORCHESTRATION.md` |
| final certification rubric | `SENIOR_MONITOR.md` |
| extracting a service from a monolith | `SERVICE_EXTRACTION_PLAYBOOK.md` |
| record templates, CI, pre-commit | `templates/` |

## The loop (every request)
```
new [--kind create-feature|update-feature|fix|chore] -> R1 classify -> R2 blast radius -> R3 baseline -> R4 plan -> R5 implement -> R6 verify --full -> R7 review -> R8 document -> R9 certify -> R10 close
```
Commands: `kmg.py request new|advance|status|list|reopen|slop`, `kmg.py slop`, `kmg.py verify [--full]`, `kmg.py certify`. Stage order is fixed; a red gate stops
the run; editing after R6 invalidates verification (tree fingerprint). Details: `REQUEST_LIFECYCLE.md`.

**Anti-slop is part of writing, not of testing** (`ANTI_SLOP.md`): the plan decides what not to build; during R5 run
`kmg.py request slop <id>` after each slice (seconds, no build or tests); R6 refuses slop errors before the toolchain starts.
It also runs in plain `verify` and the git hooks, so it holds when tests are skipped for speed.

## Required closing report
Every completed task ends with **تم إنجازه**, **تم تحسينه**, **المتبقي** (language per onboarding), with evidence, unverified work named, and the next
highest-value improvement.

## Token budgeting (hard rules)
1. Structure before scan: read the smallest file that can falsify the claim; `.kmg/architecture.md` before opening code.
2. Search first, read second: a line-numbered hit plus a bounded window beats a full-file read.
3. One pass per file: decide the question before opening it.
4. Narrowest test filter first; widen on red.
5. Records hold command, number, delta, never transcripts.
6. All scratch lives in `.kmg/temp/` (git-ignored by contract). A scratch file elsewhere is a defect fixed in the same session.

## Role routing
One primary role per task, chosen by the files and runtime actually touched: `roles/general-software-architect.md` (tie-breaker, cross-cutting),
`dotnet-architect.md`, `frontend-architect.md` (React, Vite, Next.js), `flutter-dart-architect.md`, `security-pentest-architect.md`, `ux-quality-architect.md`.
Any UI in scope adds `ux-quality-architect.md` and `UI_UX_WORKFLOW.md` (brief at R4, review on the running screen at R7, screenshots at R9).
If other specialist skills are installed (UI/UX, Flutter, security, performance), load them alongside; KMG stays the lifecycle and evidence authority.
Never apply a role's framework preference against the repository's existing architecture without recording the trade-off.
In team mode the role slot in `.kmg/team.md` decides the primary role file (`TEAM_WORKFLOW.md` section 1).

## Multi-agent council
For large tasks with independent slices (implement, review, security, UX, certify) follow `MULTI_AGENT_ORCHESTRATION.md`: disjoint write sets,
each agent returns `DONE | FINDINGS_ONLY | REWORK_REQUIRED | BLOCKED`, nobody certifies their own work, the orchestrator stays accountable.

## Non-negotiables
1. Classify before touching; schema/permission/feature-key/project-file changes are FEATURE minimum.
2. Read the state before writing (HEAD, working tree, touched lines).
3. Read the runtime before claiming visibility (container start time vs change time).
4. A red gate stops the run; fix and re-run from that stage.
5. No invented values: unresolved currency, rate, owner id, market is refused or explicit-unknown.
6. Verify every write by shape (line count, non-ASCII count, diff stat).
7. Money features ship with their triple (grant writer, renewal biller, pinning tests) or do not ship.
8. Time comes only from `IClock`; features follow plan, implement, review, document.
9. Git authority is whatever onboarding recorded; never push without explicit instruction.
10. Register every claim; SKIPPED/BLOCKED/GATED never count as passed.
11. Disclose residue with the missing prerequisite named.
12. No slop (`ANTI_SLOP.md`): reuse before adding, domain names, no swallowed errors, no placeholder data, no filler in text;
    judged on what the change writes, before build and tests.

## Failure modes this exists to prevent
The false green · the stale runtime · the invented value · the corrupted write · the free renewal · the double bill · the stale record ·
**the stale verification** (evidence from a tree that has since changed) · **the plausible slop** (generic code, copy and
screens that pass a glance and cost every later reader).
The masked build failure (a pipe hides the build's exit code) and the no-network `--no-cache` trap: rules in
`PLAYBOOK.md` §2, rules 7 and 8.

## Worktrees
Before delegating work into an isolated git worktree, confirm the skill files are git-tracked: `MULTI_AGENT_ORCHESTRATION.md`, *Skill visibility in git worktrees*.

## Known gaps (stated, not hidden)
Runtime-staleness check needs Docker and `project.config.json`; coverage, mutation testing, load tests and DAST are not enforced by a script;
earlier "measured outcomes" (token saving, defect counts) came from a source deployment and are **not reproducible from this package**: treat them as anecdotes.

## Layout
```
kmg-agent-skill/
  SKILL.md  ONBOARDING.md  TEAM_WORKFLOW.md  STACK_RULES.md  REQUEST_LIFECYCLE.md  FEATURE_WORKFLOWS.md  CHECKS.md  ANTI_SLOP.md  UI_UX_WORKFLOW.md  CLEAN_FRONTEND.md  PLAYBOOK.md  QUALITY_GATES.md  PERFORMANCE.md  NETWORK_AND_JOBS.md
  MULTI_AGENT_ORCHESTRATION.md  SENIOR_MONITOR.md  SERVICE_EXTRACTION_PLAYBOOK.md  README.md  SUMMARY.md  VERSION
  roles/            six review roles
  templates/        structure.md business.md workflow.md feature-review.md plan-create-feature.md plan-update-feature.md review-feature.md
                    ui-brief.md ui-review.md team.md ci-dotnet.yml ci-web.yml ci-flutter.yml pre-commit.sh commit-msg.sh
  scripts/          kmg.py (+ kmg/ package: slop.py, slop_rules.py)  kmg.ps1  check-env.ps1  smart-search.ps1  read-blueprints.ps1  init-temp.*  run-task-pipeline.ps1
                    senior-monitor.ps1 (mechanical pre-check)  certify.ps1  validate-quality-gates.ps1
  project.config.example  field-lessons.example  agents/openai.yaml
```
Per-project, created by onboarding: `.kmg/` in the repository root.

Versioning: semantic. Rules are added only when anchored to a defect class with evidence; corrections are appended with dates.
