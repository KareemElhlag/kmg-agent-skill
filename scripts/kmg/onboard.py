# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""First-run onboarding: detect -> ask -> place files in .kmg/ -> derive rules.  Idempotent, never overwrites silently."""
import os, sys
from . import SKILL_VERSION
from .detect import detect
from .rules import build_rules
from .util import ensure_kmg, kmg_dir, load_json, save_json, write, read, now

STYLE_LABEL = {"modular-monolith": "Modular monolith", "clean-layers": "Clean layers", "unknown": "Other"}


def questions(det):
    """Questions the agent must ask (via AskUserQuestion, max 4 per round). Defaults come from detection."""
    docs = [d for d in det["docs"] if "architecture" in d.lower()][:1]
    docs_dir = os.path.dirname(docs[0]) if docs else None
    q = [
        {"round": 1, "id": "kind", "header": "Project kind", "question": "What kind of project is this?", "multi": False,
         "options": [("Backend API", "Services, domain logic, database"), ("Web frontend", "Browser app"),
                     ("Mobile app", "Flutter / native"), ("Full-stack / mixed", "Several parts in one repo")],
         "default": "Backend API" if "dotnet" in det["stacks"] else "Full-stack / mixed"},
        {"round": 1, "id": "architecture", "header": "Architecture", "question": "Which architecture style should the code follow?", "multi": False,
         "options": [("Modular monolith", "One deployable, strict module boundaries"), ("Clean layers", "Domain/Application/Infrastructure/API"),
                     ("Microservices", "Independent services"), ("Other", "Describe in the notes")],
         "default": STYLE_LABEL.get(det["style_guess"], "Other")},
        {"round": 1, "id": "isolation", "header": "Isolation", "question": "How is data isolated between owners?", "multi": False,
         "options": [("Per store/owner id", "Every query scoped to the owning store or user"), ("Multi-tenant", "Tenant id on every row"),
                     ("Single owner", "No isolation needed"), ("Decide later", "Mark as open decision")], "default": "Per store/owner id"},
        {"round": 1, "id": "money", "header": "Money", "question": "Does the system handle money or entitlements?", "multi": False,
         "options": [("Yes, now", "Payments, pricing, balances exist"), ("Planned", "Will be added; rules apply when it starts"), ("No", "No money surface")], "default": "Planned"},
        {"round": 2, "id": "docs_home", "header": "Docs home", "question": "Where do architecture and design documents live?", "multi": False,
         "options": [(docs_dir or "docs/", "Detected folder" if docs_dir else "Create under docs/"), (".kmg/", "Keep everything under .kmg/"), ("Other", "Describe in the notes")],
         "default": docs_dir or "docs/"},
        {"round": 2, "id": "git_flow", "header": "Git flow", "question": "Which git workflow is used?", "multi": False,
         "options": [("Trunk (master/main)", "Small commits straight to the main branch"), ("Feature branches + PR", "Review before merge"), ("Gitflow", "develop/release branches")],
         "default": "Trunk (master/main)"},
        {"round": 2, "id": "git_authority", "header": "Git authority", "question": "What may the agent do in git?", "multi": False,
         "options": [("Commit only when asked", "Never commit or push by itself"), ("Commit after verify passes", "Local commits, never push"), ("Commit and push", "Full authority")],
         "default": "Commit only when asked"},
        {"round": 2, "id": "test_gate", "header": "Test gate", "question": "How strict is the test gate before a request closes?", "multi": False,
         "options": [("Full suite", "Whole test suite must pass"), ("Focused then full", "Narrow filter first, full suite before close"), ("Build only", "Compile check only")],
         "default": "Focused then full"},
        {"round": 3, "id": "language", "header": "Report language", "question": "Language of reports and explanations?", "multi": False,
         "options": [("Egyptian Arabic", "Closing report: تم إنجازه / تم تحسينه / المتبقي"), ("Modern Standard Arabic", "Formal Arabic"), ("English", "English only")],
         "default": "Egyptian Arabic"},
        {"round": 3, "id": "protected_paths", "header": "Protected", "question": "Which areas need explicit approval before the agent edits them?", "multi": True,
         "options": [("Migrations", "Generated EF migrations"), ("CI/CD files", ".github/workflows, pipelines"), ("Config & secrets", "appsettings*, .env"), ("Solution & package props", "Directory.*.props, global.json")],
         "default": ["Migrations", "CI/CD files", "Config & secrets"]},
        {"round": 3, "id": "security_review", "header": "Security", "question": "Which changes require a security review stage?", "multi": False,
         "options": [("Auth, money, personal data", "Recommended"), ("Everything FEATURE and above", "Stricter"), ("Only on request", "Lenient")],
         "default": "Auth, money, personal data"},
        {"round": 3, "id": "strictness", "header": "Strictness", "question": "How strict should the gates be?", "multi": False,
         "options": [("Strict (fail-closed)", "Warnings count as errors, vulnerable packages block"), ("Balanced", "Warnings tracked as residue")], "default": "Strict (fail-closed)"},
        {"round": 4, "id": "ui_stack", "header": "UI stack", "question": "Which user interfaces does this repository build? (UI_UX_WORKFLOW.md)", "multi": True,
         "options": [("React / web", "TSX/JSX, CSS, browser"), ("Flutter / mobile", "Dart widgets"), ("Server-rendered (Razor/HTML)", "Views in the backend"), ("None", "API only: UI rules stay off")],
         "default": ["None"] if det["stacks"] == ["dotnet"] else ["React / web"]},
        {"round": 4, "id": "design_tokens", "header": "Tokens", "question": "Where do colors, spacing and type come from? Raw values outside it are flagged.", "multi": False,
         "options": [("Detect token/theme files", "tokens.*, theme.*, colors.*, tailwind.config"), ("Design system package", "Imported library is the source"),
                     ("None yet", "Create tokens before the first screen"), ("Other", "Describe in the notes")], "default": "Detect token/theme files"},
        {"round": 4, "id": "ui_evidence", "header": "UI evidence", "question": "Screenshots for a changed screen before a request closes?", "multi": False,
         "options": [("Required (UNVERIFIED if no tool)", "Missing screenshots = residue named UNVERIFIED"), ("Required strictly", "Missing screenshots fail certification"),
                     ("Optional", "Recommended only")], "default": "Required (UNVERIFIED if no tool)"},
    ]
    for item in q:
        item["options"] = [{"label": a, "description": b} for a, b in item["options"]]
    return q


def _protected_globs(labels):
    m = {"Migrations": ["**/Migrations/**"], "CI/CD files": [".github/workflows/**", "azure-pipelines.yml", ".gitlab-ci.yml"],
         "Config & secrets": ["**/appsettings*.json", "**/.env", "**/*.env"], "Solution & package props": ["Directory.*.props", "global.json", "*.slnx", "*.sln"]}
    out = []
    for l in labels or []:
        out += m.get(l, [])
    return out


def normalise(answers):
    a = dict(answers)
    a["strictness"] = "strict" if str(a.get("strictness", "Strict")).lower().startswith("strict") else "balanced"
    labels = a.get("protected_paths") or []
    a["protected_paths_labels"] = labels
    a["protected_paths"] = _protected_globs(labels)
    return a


def render_architecture(det, a):
    L = ["# Architecture (generated by `kmg.py onboard`, edit freely)", "",
         f"- Style: **{a.get('architecture', STYLE_LABEL.get(det['style_guess']))}**",
         f"- Stack: {', '.join(det['stacks']) or 'unknown'} · Solution: `{det['solution'] or '-'}`",
         f"- Data isolation: {a.get('isolation', '-')} · Money surface: {a.get('money', '-')}",
         f"- Modules: {', '.join(det['modules']) or '-'}", "",
         "## Layers and allowed dependencies (enforced by `kmg.py verify`)", "",
         "| Layer | May reference | Forbidden packages |", "|---|---|---|"]
    r = build_rules(a, det)["layers"]
    for k, v in r.items():
        L.append(f"| {k} | {', '.join(v['may_reference_layers'])} | {', '.join(v['forbidden_packages']) or '-'} |")
    L += ["", "Cross-module rule: a module may reference another module only through its `contracts` layer.", "",
          "## Projects", "", "| Project | Layer | Module | Test? |", "|---|---|---|---|"]
    for p in det["projects"]:
        L.append(f"| {p['name']} | {p['layer']} | {p['module'] or '-'} | {'yes' if p['is_test'] else ''} |")
    L += ["", "## Existing documents (source of truth, not copied)", ""]
    L += [f"- `{d}`" for d in det["docs"]] or ["- none found: create them under the docs home"]
    L += ["", f"## DbContexts", ""] + ([f"- `{d}`" for d in det["dbcontexts"]] or ["- none"])
    L += ["", f"Migrations present: {'yes (' + str(len(det['migrations'])) + ' snapshot(s))' if det['migrations'] else 'NO'}", ""]
    return "\n".join(L)


def render_workflow(det, a):
    return "\n".join([
        "# Working agreement (generated by `kmg.py onboard`)", "",
        f"- Git flow: {a.get('git_flow')} · Agent git authority: **{a.get('git_authority')}**",
        f"- Test gate: {a.get('test_gate')} · Strictness: {a.get('strictness')}",
        f"- Security review required for: {a.get('security_review')}",
        f"- Report language: {a.get('language')} (closing report: تم إنجازه / تم تحسينه / المتبقي)",
        f"- Protected areas (ask before editing): {', '.join(a.get('protected_paths_labels', [])) or 'none'}",
        f"- UI: {', '.join(a.get('ui_stack') or []) if isinstance(a.get('ui_stack'), list) else a.get('ui_stack', 'not asked')} · tokens: {a.get('design_tokens', '-')} · screenshots: {a.get('ui_evidence', '-')}",
        "- Anti-slop (ANTI_SLOP.md) is judged while writing and before build/tests: `kmg.py request slop <id>` after each slice; it also runs when tests are skipped.", "",
        "## Request lifecycle", "",
        "Every request follows `kmg.py request` stages R0 → R9 (see REQUEST_LIFECYCLE.md in the skill).",
        "A request cannot close without a fresh green `kmg.py verify` on the current tree.", "",
        "## Commands", "",
        "- `python <skill>/scripts/kmg.py verify` static checks (add `--full` to run build/test/format/vulnerability scan)",
        "- `python <skill>/scripts/kmg.py request new \"<verbatim request>\"`",
        "- `python <skill>/scripts/kmg.py certify --request <id>`", ""])


def render_business(a):
    t = read(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "templates", "business.md"))
    return f"<!-- money surface: {a.get('money')} · isolation: {a.get('isolation')} -->\n{t}"


def apply(root, det, answers, force=False):
    d = ensure_kmg(root)
    a = normalise(answers)
    prof_path = os.path.join(d, "profile.json")
    if os.path.exists(prof_path) and not force:
        return {"status": "exists", "path": prof_path}
    rules = build_rules(a, det)
    placed = []
    for name, text in (("architecture.md", render_architecture(det, a)), ("workflow.md", render_workflow(det, a)), ("business.md", render_business(a))):
        p = os.path.join(d, name)
        if os.path.exists(p) and not force:
            continue
        write(p, text)
        placed.append(name)
    save_json(os.path.join(d, "rules.json"), rules)
    save_json(prof_path, {"skill_version": SKILL_VERSION, "onboarded_at": now(), "answers": a,
                          "detected": {k: det[k] for k in ("stacks", "solution", "modules", "style_guess", "ci", "flags", "git_remote", "changelog")}})
    write(os.path.join(d, "README.md"), "# .kmg\n\nProject memory for the KMG skill: `profile.json` (answers), `rules.json` (enforced rules), "
          "`architecture.md`, `workflow.md`, `business.md`, `requests/` (one folder per request), `temp/` (git-ignored scratch).\n"
          "Commit everything except `temp/`. Re-run `kmg.py onboard --force` to regenerate.\n")
    return {"status": "onboarded", "placed": placed + ["rules.json", "profile.json", "README.md"], "dir": d}


def interactive(det):
    answers = {}
    for item in questions(det):
        print(f"\n[{item['round']}] {item['question']}")
        for i, o in enumerate(item["options"], 1):
            print(f"  {i}. {o['label']} - {o['description']}")
        default = item["default"]
        raw = input(f"  choice{'s (comma)' if item['multi'] else ''} [default: {default}]: ").strip()
        if not raw:
            answers[item["id"]] = default
        else:
            idx = [int(x) - 1 for x in raw.replace(" ", "").split(",") if x.isdigit()]
            labels = [item["options"][i]["label"] for i in idx if 0 <= i < len(item["options"])]
            answers[item["id"]] = labels if item["multi"] else (labels[0] if labels else default)
    return answers


def command(root, args):
    import json
    det = detect(root)
    prof = os.path.join(kmg_dir(root), "profile.json")
    if "--questions" in args:
        print(json.dumps({"onboarded": os.path.exists(prof), "detected": {k: det[k] for k in ("stacks", "solution", "modules", "style_guess", "docs", "ci", "flags")},
                          "questions": questions(det)}, ensure_ascii=False, indent=2))
        return 0
    if os.path.exists(prof) and "--force" not in args:
        p = load_json(prof, {})
        print(f"Already onboarded at {p.get('onboarded_at')} (skill {p.get('skill_version')}). Use --force to redo. Rules: .kmg/rules.json")
        return 0
    answers = None
    if "--answers" in args:
        answers = load_json(args[args.index("--answers") + 1], None)
        if answers is None:
            print("cannot read answers file", file=sys.stderr)
            return 2
    elif "--defaults" in args:
        answers = {q["id"]: q["default"] for q in questions(det)}
    elif sys.stdin.isatty():
        answers = interactive(det)
    else:
        print("No answers. Ask the questions (run with --questions), then re-run with --answers <file.json>, or use --defaults.", file=sys.stderr)
        return 2
    res = apply(root, det, answers, force="--force" in args)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0
