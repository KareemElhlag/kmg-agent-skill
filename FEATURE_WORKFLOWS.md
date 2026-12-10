<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# Feature Workflows: create-feature and update-feature

Both start with planning, then implementation, then review, then documentation. No shortcut: the gates refuse the next stage.

```
plan (R4, user approves) -> implement (R5) -> verify (R6) -> review (R7) -> document (R8) -> certify (R9) -> close (R10)
```

## create-feature
`kmg.py request new "<request>" --kind create-feature` creates `.kmg/requests/<id>/plan.md` from `templates/plan-create-feature.md`.
1. **Plan:** fill Goal and scope, Non-goals, Domain and invariants, Contracts, Persistence and migration, Security and isolation, Errors and messages,
   Test plan, Time and dependencies (IClock only), Anti-slop design (what is reused, what is not built), Documentation plan (backticked doc paths),
   Rollout and rollback. UI in scope: also `ui-brief.md` (`UI_UX_WORKFLOW.md`). Show it to the user; only their approval
   words go into `--approved`. Implementation does not start before that.
2. **Implement** in dependency order (Domain, Application, Infrastructure, API), tests with the code, declared scope only.
   After each slice: `kmg.py request slop <id>` (anti-slop on what was just written, before any build or test).
3. **Verify** (`R6`): layers, rules, secrets, build, test, format, vulnerabilities. `review.md` is scaffolded when it passes.
4. **Review** (`R7`): review the diff against the plan; fill every section of `review.md`, including *Anti-slop review* (write "none found" only after checking).
   UI: `ui-review.md` on the running screen, screenshots in `.kmg/temp/ui/<id>/`. Security note required.
5. **Document** (`R8`): every doc promised in the plan exists, at least one **new** document is added, the build-log/changelog has its entry; final verify re-runs.

## update-feature
`--kind update-feature` uses `templates/plan-update-feature.md`: Current behavior (must cite existing files read from the tree), Change (delta only),
Compatibility and contract diff, Data and migration impact, Regression risk and tests to update, Security and isolation impact, Time and dependencies,
Anti-slop design, Documentation to update, Rollback. Same stages and the same approval, review and documentation gates; the documentation must **update** the existing docs
listed in the plan (a new document is not required) plus the build-log entry.

## What the agent must do at each approval point
- Present the plan in the chat (summary + the file path), wait for the user's explicit yes, record their words. A plan the agent approved itself is invalid.
- If review finds a defect: `request reopen <id> --to R5`, fix, and re-run from R6.
- If the plan turns out wrong during implementation: reopen to R4, change `plan.md`, get approval again.

## Always, in both workflows
Time only through `IClock` · errors in the module catalog (en/ar/ru) · owner/store isolation tests · documentation in the same request, never "later" ·
anti-slop while writing, before build and tests (`ANTI_SLOP.md`).
