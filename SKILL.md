---
name: kmg-agent-skill
description: Evidence-driven engineering workflow for AI agents on real codebases. On first run in a project it asks onboarding questions and stores architecture/workflow/rules in .kmg/; every request then follows lifecycle R0-R10 with scripts that read the code (layers, rules, secrets, build/test) and a fresh-evidence certification before closing.
version: 2.5.0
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

## When to load the rest
Load this skill for repository-changing work where a claim must survive audit. Do not load it for isolated content edits,
one-shot scripts, or tasks with no repository footprint. Read only the file the task needs:

| Need | File |
|---|---|
| first run on a project | `ONBOARDING.md` |
| doing a request (any change) | `REQUEST_LIFECYCLE.md` |
| creating or updating a feature (plan, approval, review, documentation) | `FEATURE_WORKFLOWS.md` |
| what the scripts verify | `CHECKS.md` |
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
Commands: `kmg.py request new|advance|status|list|reopen`, `kmg.py verify [--full]`, `kmg.py certify`. Stage order is fixed; a red gate stops
the run; editing after R6 invalidates verification (tree fingerprint). Details: `REQUEST_LIFECYCLE.md`.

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
`dotnet-architect.md`, `frontend-architect.md`, `flutter-dart-architect.md`, `security-pentest-architect.md`, `ux-quality-architect.md`.
If other specialist skills are installed (UI/UX, Flutter, security, performance), load them alongside; KMG stays the lifecycle and evidence authority.
Never apply a role's framework preference against the repository's existing architecture without recording the trade-off.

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

## Failure modes this exists to prevent
The false green · the stale runtime · the invented value · the corrupted write · the free renewal · the double bill · the stale record ·
**the stale verification** (evidence from a tree that has since changed).
- **The masked build failure** — `docker compose build ... | tail -N; echo "$?"` (or any pipe) reports the
  *pipe's* exit code, not the build's; a real compile failure under a truncating pipe has reconciled as success
  more than once in this project's own history. Always capture the build command's own exit code directly
  (`cmd; ec=$?` or PowerShell's `$LASTEXITCODE`/`$?` read immediately after, before any other command runs), and
  only then optionally view a tail of the saved log.
- **The no-network `--no-cache` trap** — `docker compose build --no-cache` forces a full rebuild, which requires
  re-pulling base images and packages; on a disconnected or restricted network it can fail outright, or (worse)
  silently fall back to whatever cached layers Docker still has despite `--no-cache`, depending on daemon
  behavior and registry mirror config. Before relying on `--no-cache` as "proof of a fresh build," confirm
  network reachability to the registries the Dockerfile actually pulls from, and verify freshness directly
  against the artifact (file timestamp *inside* the running container, e.g. `docker exec <container> stat
  <dll-or-bundle>`), never against the build log's own claim of success alone.

## Skill visibility in git worktrees `.claude/skills` visibility inside a git worktree

A background agent running inside an isolated `git worktree` (e.g. via the `Agent` tool's
`isolation: "worktree"`) shares the repository's git history but gets its own working-tree checkout. If
`.claude/skills/` (this skill, and any sibling skill) is itself git-tracked, the worktree checkout *does* contain
it at the same relative path, and the skill loads normally. If it is instead untracked (local-only, `.gitignore`d,
or living outside the repo's tracked tree — e.g. synced only to the main checkout by an external tool), a
worktree agent will not see it at all, and silently falls back to no skill guidance rather than erroring loudly.
**Before delegating work into an isolated worktree, confirm `git ls-files .claude/skills` returns the expected
files from the repository root** — a worktree inherits only what git tracks, never what merely exists on disk in
the main checkout. If a needed skill file is untracked, either track it (if it contains no secrets/local paths)
or pass its essential content inline in the agent's prompt instead of assuming the worktree can load it.

## Known gaps (stated, not hidden)
Runtime-staleness check needs Docker and `project.config.json`; coverage, mutation testing, load tests and DAST are not enforced by a script;
earlier "measured outcomes" (token saving, defect counts) came from a source deployment and are **not reproducible from this package**: treat them as anecdotes.

## Layout
```
kmg-agent-skill/
  SKILL.md  ONBOARDING.md  REQUEST_LIFECYCLE.md  FEATURE_WORKFLOWS.md  CHECKS.md  PLAYBOOK.md  QUALITY_GATES.md  PERFORMANCE.md  NETWORK_AND_JOBS.md
  MULTI_AGENT_ORCHESTRATION.md  SENIOR_MONITOR.md  SERVICE_EXTRACTION_PLAYBOOK.md  README.md  SUMMARY.md  VERSION
  roles/            six review roles
  templates/        structure.md business.md workflow.md feature-review.md plan-create-feature.md plan-update-feature.md review-feature.md ci-dotnet.yml pre-commit.sh
  scripts/          kmg.py (+ kmg/ package)  kmg.ps1  check-env.ps1  smart-search.ps1  read-blueprints.ps1  init-temp.*  run-task-pipeline.ps1
                    senior-monitor.ps1 (mechanical pre-check)  certify.ps1  validate-quality-gates.ps1
  project.config.example  field-lessons.example  agents/openai.yaml
```
Per-project, created by onboarding: `.kmg/` in the repository root.

Versioning: semantic. Rules are added only when anchored to a defect class with evidence; corrections are appended with dates.
