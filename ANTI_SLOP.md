<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# Anti-slop: the standard

**Slop** is output that looks like work and carries none: generic, padded, unverified, not fitted to this codebase.
It is a defect class like the false green: it passes review by looking plausible, and it costs every later reader.
This file is the human side; `scripts/kmg/slop_rules.py` is the enforced side (`.kmg/rules.json` → `slop`).

## 1. When it applies: while writing, before any build or test

Anti-slop is a construction rule, not a test. It runs at three points, all before the toolchain:

| Point | What happens | Command |
|---|---|---|
| R4 plan | the plan decides what NOT to build (section 2) and, for UI, the brief (`UI_UX_WORKFLOW.md`) | `plan.md` → *Anti-slop design*, `ui-brief.md` |
| R5 while writing | after each slice, judge the lines this request added | `kmg.py request slop <id>` (seconds, no build, no tests) |
| R6 gate | slop errors stop the run **before** build and tests start | `request advance <id> R6` |

It also runs in plain `kmg.py verify` (no `--full`), in the pre-commit hook and in the commit-msg hook. So when tests are
skipped for speed, anti-slop still holds: it never depends on the toolchain.

Only **added lines** are judged (diff against the request start, else `HEAD`, plus untracked files). Legacy code does not
drown the signal; `kmg.py slop --all` audits the whole repository when wanted.

## 2. Before writing code (decided in the plan)

1. **Reuse before adding.** Name the existing building block (backticked path) for each need. A new abstraction needs a
   second real caller today, not a possible one tomorrow.
2. **Smallest delta.** No speculative options, flags, overloads or "for later" parameters. Delete what the change makes dead.
3. **Domain names.** Types and members say the responsibility (`OrderHolds`, `StoreHoldBlocker`), never `Helper`,
   `Manager`, `Utils`, `Data`, `Temp`, `New`.
4. **One error path.** Fail, surface, or handle with a reason; never swallow. No defensive checks for states the types already exclude.
5. **Comments say why.** A comment that repeats the code is deleted; a decision, constraint or link stays.
6. **Real data.** No lorem, no John Doe, no invented metrics on screens or in docs; samples are labelled as samples.

## 3. Catalog (what the check catches, and what replaces it)

`error` stops the run; `warn` is residue: fix it, or accept it with owner + expiry at R6. False positive on one line:
add `kmg:allow-slop <rule-id> <reason>` on that same line (the reason is the audit trail).

| Rule | Severity | Slop | Instead |
|---|---|---|---|
| `slop-ai-artifact` | error | "here is the updated code", "your logic here", `// ... existing code` | the real code, or nothing |
| `slop-placeholder-data` | error | lorem ipsum, John Doe, test@test.com outside tests | real or labelled sample data |
| `slop-commented-code` | error | `// const old = load();` | delete; git keeps history |
| `slop-unowned-marker` | error | `TODO` / `FIXME` with no owner | `TODO(owner, #issue): what` or do it now |
| `slop-swallowed-error` | error | `catch {}`, `.catch(() => {})`, `except: pass` | handle, surface or rethrow |
| `slop-debug-output` | error | `console.log`, Dart `print(` in shipped code | the project logger |
| `slop-narrating-comment` | warn | `// loop through the items` | delete, or explain why |
| `slop-generic-type-name` | warn | `OrderHelper`, `DataManager`, `CommonUtils` | name the responsibility |
| `slop-generic-variable` | warn | `var data =`, `temp`, `obj` | name what it holds |
| `slop-ts-any` | warn | `: any`, `as any` | a typed boundary |
| `slop-ui-emoji` | error | emoji as status or decoration in UI strings | design-system icon + words |
| `slop-ui-vague-error` | error | "Something went wrong", "حدث خطأ ما" | what failed + what to do next |
| `slop-ui-zindex` | error | `z-index: 9999` | the layering scale |
| `slop-ui-raw-color` | warn | hex/rgb outside token or theme files | a token |
| `slop-ui-ai-gradient` | warn | default purple/indigo gradients | the brand palette |
| `slop-ui-inline-style` | warn | `style={{...}}` | component or token |
| `slop-ui-important` | warn | `!important` | fix the specificity |
| `slop-unproven-claim` | error | "fully tested", "production-ready", "جاهز للإنتاج" with no evidence on the line | the command and its numbers, or drop the claim |
| `slop-phrase` | error | filler/marketing: seamless, leverage, robust and scalable, بشكل احترافي, حل متكامل | the concrete fact |
| `slop-commit` | error | commit subject "update", "fix", "wip", under 12 chars | what changed and why |

The phrase list (English and Arabic) is in `rules.json` → `slop.phrases`: add the project's own offenders there, with
the reason in the commit. It is judged in documentation, UI copy (strings, i18n files), records, closing reports and
commit messages.

## 4. Review of the diff (R7: not checkable by a regex)

The script cannot see these; the reviewer writes what was checked in *Anti-slop review* (features) or `--slop` (fixes):

- an abstraction, interface or layer with one implementation and no second caller;
- code copied from a neighbour instead of reusing it; two names for one concept;
- tests that cannot fail: asserting the mock, asserting what was just set, no assertion on behaviour;
- options, parameters, configuration nobody asked for; dead branches kept "just in case";
- documentation that restates the code, repeats itself, or opens and closes with ceremony;
- a report or message that claims more than the evidence shows.

## 5. Text the agent writes (reports, records, commit messages)

- Lead with the result; one fact per sentence; numbers and paths instead of adjectives.
- Every claim carries its evidence (command, count, file). Unverified work is named UNVERIFIED, never implied.
- No preamble, no recap of the conversation, no closing pleasantries.
- The closing report (R10) is judged: filler phrases and unproven claims refuse the stage.

## 6. Known gaps (stated)

Regexes catch surface slop only. Semantic slop (section 4) is a review duty, recorded in the review and checked by
`certify` only for presence. False positives are expected at first: each one is fixed in `rules.json` or marked on the
line, never by turning the check off.
