<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# Onboarding: first run on any new project

**Trigger:** the repository has no `.kmg/profile.json`. Do this before anything else, then never ask again.

## Agent procedure
1. Run `python <skill>/scripts/kmg.py onboard --questions`. It reads the repo (stacks, projects, layers, modules, docs, CI,
   DbContexts, migrations) and prints detected facts plus 15 questions in 4 rounds, each with a detected default.
2. Ask the questions with `AskUserQuestion` (max 4 per call: round 1, 2, 3, 4). The first option is the detected default.
   Never ask something the detection already proves; never skip a round.
3. Save the answers as a JSON object `{ "<id>": "<label>" | ["<label>", ...] }` and run
   `kmg.py onboard --answers answers.json`. No terminal available? `--defaults` accepts all defaults (say so to the user).
4. Read what it placed, then work by it:

| Placed file | Content | Used by |
|---|---|---|
| `.kmg/profile.json` | answers + detection snapshot | every command |
| `.kmg/rules.json` | layer rules, code rules, anti-slop rules and phrases (`slop`), secret patterns, limits, protected paths, toolchain gates (editable) | `slop`, `verify`, `request`, `certify` |
| `.kmg/architecture.md` | style, layer table, projects, modules, links to existing docs, DbContexts, migration status | read at R2 |
| `.kmg/workflow.md` | git authority, test gate, language, protected areas, lifecycle | read at R0 |
| `.kmg/business.md` | invariants and money-surface template | FEATURE/MAJOR work |
| `.kmg/requests/` | one folder per request (state + record) | lifecycle |
| `.kmg/temp/` | git-ignored scratch and verify evidence | scripts |

Existing documents (ADRs, design docs) are **referenced, never copied**: they stay the source of truth.

## The questions (ids)
Round 1: `kind`, `architecture`, `isolation`, `money` · Round 2: `docs_home`, `git_flow`, `git_authority`, `test_gate`
Round 3: `language`, `protected_paths` (multi), `security_review`, `strictness`
Round 4 (UI and anti-slop): `ui_stack` (multi), `design_tokens`, `ui_evidence`

Projects onboarded before 2.6.0 get the default anti-slop rules without re-onboarding; `onboard --force` writes them into
`rules.json` (`slop`) so the team can tune the phrase list and severities there.

## Rules
- Commit `.kmg/` (except `temp/`, already git-ignored): the team shares the same rules.
- Re-onboarding: `onboard --force` regenerates files; review the diff before accepting.
- `rules.json` is the contract the scripts enforce. A rule that is wrong for this project is edited there, with the reason in the commit.
- Git authority from the answers is binding: never commit or push beyond it.
