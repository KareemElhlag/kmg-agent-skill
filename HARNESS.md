<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# Harness: finishing big projects without loops

The loop that wastes time is: the agent forgets, re-researches, declares something done that was only tested against a mock, and the user finds the break by hand. The harness removes the causes, not the symptoms.

## The five rules
1. **A list, approved once.** `.kmg/harness/features.json` holds every feature with 2+ verifiable steps. The user approves it one time (`harness approve --words`). Titles and steps are then locked by a hash: an agent can change status and evidence, never what "done" means. Changing it needs the user's words (`harness amend`).
2. **Failing until proven.** Every feature starts `failing`. `harness pass <id> --evidence <file>` refuses without a real file, without a passing smoke run, with a broken lock, or with uncommitted work. There is no way to say "done" by writing it.
3. **One feature at a time, from a handoff.** `harness next --start` takes the first failing feature; only one may be `in_progress`. A session begins by reading the last entry of `.kmg/harness/progress.md` and ends with `harness handoff` on a clean tree. A new session never needs the story retold.
4. **The running system is the judge.** `.kmg/harness/init.*` brings the environment up; `harness smoke` runs the commands in `harness.json` and saves a JSON proof. If the base is broken, fixing it comes before any new feature. A mock is never evidence for a feature that is about the real system.
5. **A different reader tries to break it.** `roles/harness-evaluator.md`: it walks the steps on the running system, tries three ways the steps do not name, saves proof files, and answers pass, fail or blocked. The builder does not grade itself.

## Fewer gates, not fewer checks
`request new "..." --kind create-feature --feature F003` links a request to an approved feature. The plan still has to be complete (R4 checks every section), but the user's approval of the list counts as the plan approval, so there is no extra round trip per feature. R5 slop, R6 verify, R7 review, R8 document, R9 certify and R10 close stay, and still bind to the tree fingerprint.

## Session script
```
python kmg.py harness status          # where are we
python kmg.py harness next --start    # take the first failing feature (prints the steps and the last handoff)
.kmg/harness/init.ps1                 # bring the system up (project specific)
python kmg.py harness smoke           # the base works on the running system
python kmg.py request new "..." --kind create-feature --feature F003   # R1..R10
python kmg.py harness smoke           # again, on the finished work; the evaluator saves proof files
python kmg.py harness pass F003 --evidence .kmg/harness/evidence/f003-signin.png,.kmg/harness/evidence/f003-api.json
python kmg.py harness handoff --done "..." --state "..." --next "..."
```

## Blocked is a status, not a stall
When a feature needs something only the user has (a reference image, an account, a decision, a machine), `harness block <id> --by "what and who"` and move to the next feature. The report lists blocked features first.

## What the harness cannot do
It cannot run Docker or a browser the agent cannot reach. The fix is that the user (or CI) runs `init` and `smoke` on the real machine and the agent reads the evidence file. It cannot make a wrong feature list right: the list is the user's decision, so keep steps observable ("the row count matches the API response") rather than vague ("works well").

## Commands
`harness init --goal "..." [--features seed.json]` | `add --title --steps "a|b|c"` | `approve --words` | `amend <id>|--new ... --words` | `status` | `next [--start]` | `smoke` | `pass <id> --evidence f1,f2` | `fail <id> --note` | `block <id> --by` | `handoff --done --state --next` | `check`. Templates: `templates/harness.json`, `harness-init.ps1`, `harness-init.sh`, `harness-features.json`.
