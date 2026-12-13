<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# Team mode: who owns each stage, and what each role reads

Use this file when the work is done by a team of named agents (or people) instead of one agent. The lifecycle, the gates
and the evidence rules do not change (`REQUEST_LIFECYCLE.md`); team mode only says **who** runs each stage and **which files**
each role opens. The people are listed per project in `.kmg/team.md` (copy `templates/team.md` there and fill it).

**Read only your role's section below (section 3), plus the stage you are in.** Opening a file outside your reading set is
allowed when a stage needs it; name the reason in the request record.

## 1. Role slots

| Role id | Owns | Never does |
|---|---|---|
| `owner` | approves the plan (R4) and the release; decides scope and priority | implements or certifies |
| `pm` | intake, classification, plan, closing report; keeps the request inside the approved scope | approves their own plan; edits code |
| `backend` | .NET API, domain, persistence, migrations, backend tests | reviews or certifies their own change |
| `frontend` | web (Next.js public pages, React + Vite dashboards) and Flutter mobile, UI tests | reviews or certifies their own change |
| `qa` | review (R7), Senior Monitor certification (R9), the UI review on the running screen | certifies work they wrote |
| `devops` | CI, Docker, environments, deploy and rollback, runtime readback, infra security note | deploys without the owner's release approval |

One person can hold two slots in a small team, except `qa` together with the implementer of the same request:
nobody reviews or certifies their own work (`MULTI_AGENT_ORCHESTRATION.md`, Safety rules).

## 2. Stage ownership (R0 to R10)

The `P` column is the older protocol name from `PLAYBOOK.md` §1, for readers who know it.

| Stage | P | Owner | Hands to | Done when |
|---|---|---|---|---|
| R0 Intake | P0 | `pm` | `pm` | the owner's request is recorded verbatim with its kind |
| R1 Classify | P1 | `pm`, with the implementer's input on schema/permission impact | implementer | class and hard trigger written |
| R2 Blast radius | P2 | implementer (`backend` and/or `frontend`) | `pm` | files, layers and `ui` flag declared; `pm` checks they match the request |
| R3 Baseline | P2.5, P4 | implementer; `devops` reads the runtime when containers are involved | implementer | baseline verify recorded |
| R4 Plan | P5 (plan part) | `pm` writes `plan.md`; each implementer fills their sections; `frontend` writes `ui-brief.md` | `owner` | the **owner** approved the plan; only the owner's words go into `--approved` |
| R5 Implement | P5, P6 | implementer, in layer order: `backend` first (contract and endpoint), then `frontend` | implementer | slices done, `request slop` clean after each slice |
| R6 Verify | P7, P8 | implementer runs `verify --full`; `devops` owns the toolchain when a step is BLOCKED | `qa` | full verify PASS on the current tree |
| R7 Review | P8 | `qa` (`review.md`, `ui-review.md` on the running screen); security note by `devops` for CI, secrets, containers, otherwise by `qa` with `roles/security-pentest-architect.md` | implementer on REWORK, else `pm` | review complete; REWORK goes back with `request reopen <id> --to R5` |
| R8 Document | P10 | implementer writes the docs promised in the plan; `pm` checks every promised doc exists | `qa` | docs and build-log entry exist, final verify re-ran |
| R9 Certify | P11 (evidence) | `qa` runs `kmg.py certify` | `pm` | CERTIFIED or CERTIFIED_WITH_RESIDUE on the current tree |
| R10 Close | P9, P11 | `pm` writes the closing report (تم إنجازه / تم تحسينه / المتبقي) to the owner | `owner` | report accepted; commit and push only within the recorded git authority |
| Release | (after P11) | `devops`, only after the owner approves the release | `owner` | deployed artifact read back from the running environment; rollback path named |

**Weekly phases.** A phase is a set of requests the owner approved together. Each request in it still runs R0 to R10 on
its own; the phase is closed only when every request in it reached R10 or is listed as residue with an owner and a date.

**Hand-offs.** Every hand-off returns one status from `MULTI_AGENT_ORCHESTRATION.md`: `DONE`, `FINDINGS_ONLY`,
`REWORK_REQUIRED` or `BLOCKED`, with changed files, checks run and residue. The receiver works from that status and the
request record, not from a retelling.

## 3. Reading sets (what each role opens)

Sizes are bytes of the files in this package (about 4 bytes per token for English text). The whole documentation set is
about 140 KB; one role usually needs a fifth of it or less. Everyone reads `.kmg/workflow.md` and `.kmg/team.md` once per
session (they are small and project-specific). `SKILL.md` is loaded by the skill itself.

### `pm`
- Always: `REQUEST_LIFECYCLE.md`, `FEATURE_WORKFLOWS.md`, the plan template of the request kind (`templates/plan-create-feature.md` or `templates/plan-update-feature.md`).
- When UI is in scope: `UI_UX_WORKFLOW.md` section 1 (what the brief must hold, to check the frontend's brief).
- When money or entitlements are touched: `.kmg/business.md`, `PLAYBOOK.md` §4.
- Not needed: `CLEAN_FRONTEND.md`, `STACK_RULES.md` sections 2 to 7, `CHECKS.md`, scripts.

### `backend`
- Always: `roles/dotnet-architect.md`, `STACK_RULES.md` sections 2 and 6, `ANTI_SLOP.md` sections 2 and 3.
- The `PLAYBOOK.md` section you touch: §3 architecture and EF, §4 money, §5 before a write, §6 before a "done" claim.
- When HTTP clients, messaging, retries or jobs change: `NETWORK_AND_JOBS.md`. Hot paths: `PERFORMANCE.md`.
- Not needed: `UI_UX_WORKFLOW.md`, `CLEAN_FRONTEND.md`, `STACK_RULES.md` sections 3 to 5.

### `frontend` (web)
- Always: `roles/frontend-architect.md`, `CLEAN_FRONTEND.md` sections 1 and 2, `UI_UX_WORKFLOW.md` sections 1 to 3, `STACK_RULES.md` section 1 and the section of the app you touch (3 React + Vite, 4 Next.js), section 6 for Playwright.
- Not needed: `PLAYBOOK.md` (except §6.2 live readback when a served payload changes), `NETWORK_AND_JOBS.md`, `STACK_RULES.md` sections 2 and 5.

### `frontend` (mobile)
- Always: `roles/flutter-dart-architect.md`, `CLEAN_FRONTEND.md` section 1, `UI_UX_WORKFLOW.md` sections 1 to 3, `STACK_RULES.md` sections 1 and 5.
- Not needed: `CLEAN_FRONTEND.md` section 2 (React), `STACK_RULES.md` sections 2 to 4.

### `qa`
- Always: `QUALITY_GATES.md`, `CHECKS.md`, `SENIOR_MONITOR.md`, `templates/review-feature.md`, `ANTI_SLOP.md` section 4.
- When UI changed: `roles/ux-quality-architect.md`, `UI_UX_WORKFLOW.md` sections 3 to 5, `templates/ui-review.md`.
- When the security note is yours: `roles/security-pentest-architect.md`. Test tooling: `STACK_RULES.md` section 6.
- Not needed: the stack role files of the implementer (read the diff and the plan instead), `CLEAN_FRONTEND.md`.

### `devops`
- Always: `STACK_RULES.md` section 7, `PLAYBOOK.md` §2 (runtime sync), `CHECKS.md` (the toolchain row), the CI and hook templates.
- When jobs, queues or outbound calls change: `NETWORK_AND_JOBS.md`. Security note for CI, secrets, containers: `roles/security-pentest-architect.md`.
- Not needed: `CLEAN_FRONTEND.md`, `UI_UX_WORKFLOW.md`, `FEATURE_WORKFLOWS.md`, plan templates.

### `owner`
Reads no skill file. Receives: the plan summary at R4 (to approve or change), the closing report at R10, the release request.

## 4. Rules that keep it fast

1. **One reader per fact.** The implementer reads the code; `qa` reads the diff, the plan and the evidence, not the whole tree again.
2. **Records, not retellings.** A hand-off points to the request record (`.kmg/requests/<id>/`) and the files changed; it does not paste them.
3. **Parallel only on disjoint files.** `backend` and `frontend` work in parallel once the contract (DTOs, endpoints, error codes) is fixed in the plan; before that, `frontend` waits or works on the brief.
4. **A red gate goes back to its owner.** `qa` does not fix the implementer's code; a REWORK goes back with the finding and its evidence.
5. **Known gap.** Team mode is a working agreement, not enforced by `kmg.py`: the engine does not check who ran a stage. `qa` checks in R7 that the implementer did not review their own work.
