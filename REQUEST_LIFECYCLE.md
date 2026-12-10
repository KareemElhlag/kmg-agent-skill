<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# Request Lifecycle (R0 to R10)

Every request that changes the repository goes through the same eleven stages, enforced by `kmg.py request`.
Order is fixed: **plan, implement, verify, review, document, certify, close**. A gate failure stops the run, and verification evidence is bound to the tree it ran on.
Feature work (`--kind create-feature` or `update-feature`) has stricter gates: see `FEATURE_WORKFLOWS.md`.

| Stage | Command | Gate (what must be true to enter) | Evidence recorded |
|---|---|---|---|
| R0 Intake | `request new "<verbatim text>" [--kind create-feature\|update-feature\|fix\|chore]` | text non-empty; project onboarded (warns otherwise) | verbatim request, kind |
| R1 Classify | `advance <id> R1 --class C --trigger "why"` | class in HOTFIX/PATCH/FEATURE/MAJOR; create-feature needs FEATURE+; update-feature PATCH+ | class + trigger |
| R2 Blast radius | `advance <id> R2 --files "a,b/*" --layers api,application` | scope and layers declared; schema/permission/project-file scope with a class below FEATURE is refused; UI files (or layer `ui`) mark the request `ui=true` and scaffold `ui-brief.md` | scope list, ui flag |
| R3 Baseline | `advance <id> R3 [--full]` | runs `verify`; result kept as the delta reference | errors/warnings baseline |
| R4 Plan | features: fill `plan.md` (incl. *Anti-slop design*), then `advance <id> R4 --approved "<user words>"`; others: `--plan "..."` | features: every plan section has real content, doc paths listed, the **user approved the plan**; update-feature cites existing files; UI features: `ui-brief.md` complete | plan, approval |
| R5 Implement | `advance <id> R5`, then `request slop <id>` after each slice | records start commit and tree; anti-slop is judged while writing (seconds, no build/tests) | start state, slop runs |
| R6 Verify | `advance <id> R6 [--expand-scope why] [--approved-protected why] [--accept-residue owner+expiry]` | changed files inside scope (docs allowed); protected paths approved; **no anti-slop error in what the request wrote (checked before build and tests)**; UI files changed in a feature without a brief are refused; `verify --full` PASS (BLOCKED is not PASS); warnings not above baseline | code fingerprint, toolchain |
| R7 Review | features: fill `review.md` (+ `ui-review.md` for UI); others: `advance <id> R7 --review "..." --slop "..." [--ui "..."] [--security "..."]` | code unchanged since R6 (doc edits allowed); features: review.md complete incl. *Anti-slop review*; others: an anti-slop review note, and a UI note when UI changed; FEATURE/MAJOR need a security note | findings |
| R8 Document | `advance <id> R8 [--docs-note why]` | features: docs promised in the plan exist/updated, build-log entry written, create-feature adds a NEW doc; others: a doc changed or a reason; then `verify --full` runs again on the final tree | docs list, final verification |
| R9 Certify | `advance <id> R9` | Senior Monitor returns CERTIFIED or CERTIFIED_WITH_RESIDUE on the current tree | decision |
| R10 Close | `advance <id> R10 --done ".." --improved ".." --remaining ".."` | tree still equals the verified tree; closing report complete and free of filler phrases and unproven claims | تم إنجازه / تم تحسينه / المتبقي |

Other commands: `request status [id]`, `request list`, `request check [id]` (are plan.md / ui-brief.md / review.md / ui-review.md complete?), `request slop [id]` (anti-slop on the lines added since R5), `request reopen <id> --to R5` (clears verification when returning to R8 or earlier).

## Laws
1. A red gate stops the run. Fix, then re-run from that stage: never "until green".
2. Editing code after R6 invalidates verification (go back to R6). Editing docs after R6 is expected; R8 re-verifies the final tree.
3. FEATURE minimum for any change touching schema (migrations), permissions/policies/feature keys, or `.csproj`.
4. Scope grows only with a recorded reason; protected paths change only with a recorded approval.
5. BLOCKED (tool missing, evidence absent) is never a pass.
6. HOTFIX is faster, not looser: it still needs R6, R8 and R9.
7. Git authority from onboarding limits R10: closing a request does not mean committing.
8. Time comes only from `IClock`: `verify` fails on direct `DateTime`/`DateTimeOffset` clock reads and on `TimeProvider` outside the clock implementation.
9. Anti-slop comes before build and tests (`ANTI_SLOP.md`). Skipping tests for speed never skips it.

## Classes and kinds
Classes: HOTFIX urgent incident, narrow · PATCH bounded fix, no contract/schema/permission change · FEATURE new capability, endpoint, permission or schema change · MAJOR new module/service, auth-layer or isolation-strategy change.
Kinds: `create-feature`, `update-feature` (plan/review files, user-approved plan, mandatory documentation), `fix`, `chore` (default `fix`).
