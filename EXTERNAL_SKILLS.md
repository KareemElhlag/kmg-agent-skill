<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# External skills

KMG is the process (request, evidence, review). Other skills are tools it can point to: shadcn for UI components, a database tool, a payment SDK. They live in `skills/external/<name>/SKILL.md` and are listed in `skills/external/registry.json`.

## Rules
1. An external skill never replaces a KMG gate. It helps write code; R5 slop, R6 verify and R7 review still run on what it produced.
2. Each entry records `when` (the trigger), `source`, `version` and a folder hash. `kmg.py skills check` turns red if the folder changed without being re-registered, so an unreviewed edit cannot slip in. `kmg.py verify` should be preceded by it in CI.
3. Load an external skill only when its `when` matches the request, and read only its `SKILL.md`.
4. Anything it writes is judged by the project's own rules (tokens, RTL, no raw colours, exact dependency pins). Its SKILL.md must say what to fix after it writes (see `skills/external/shadcn/SKILL.md`).
5. No secrets inside a skill folder.

## Commands
`kmg.py skills list` | `show <name>` | `add <name> --when "..." --source "..." --version "..." [--from <folder with SKILL.md>] [--refresh]` | `check`.

## Adding one
Create `skills/external/<name>/SKILL.md` (front matter `name`, `description`; then when to use, setup, where it writes, what to fix afterwards, what not to do) or point `--from` at a folder you downloaded and read. Register it, run `skills check`, commit.
