# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Request lifecycle R0..R10. State: .kmg/requests/<id>/state.json (+ record.md, plan.md, review.md for features).
Order is fixed: plan -> implement -> verify -> review -> document -> certify -> close. A stage is entered only when its gate passes;
verification evidence is bound to the tree fingerprint."""
import fnmatch, os, re, sys
from .util import (ensure_kmg, kmg_dir, load_json, save_json, read, write, now, slug, tree_fingerprint, changed_since, git_head, existed_at)
from .verify import run_verify

STAGES = ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10"]
NAMES = {"R0": "Intake", "R1": "Classify", "R2": "Blast radius", "R3": "Baseline", "R4": "Plan", "R5": "Implement", "R6": "Verify",
         "R7": "Review", "R8": "Document", "R9": "Certify", "R10": "Close"}
CLASSES = ["HOTFIX", "PATCH", "FEATURE", "MAJOR"]
KINDS = ["create-feature", "update-feature", "fix", "chore"]
FEATURE_KINDS = ("create-feature", "update-feature")
HARD_TRIGGER = [r"/Migrations/", r"(?i)(permission|polic(y|ies)|feature.?key|entitlement)", r"(?i)\.csproj$"]
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DOCS = {"paths": ["docs/**", "*.md"], "changelog": None}


# ---------- helpers
def opt(args, name, default=None):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else default


def req_dir(root, rid=None):
    base = os.path.join(kmg_dir(root), "requests")
    if rid is None:
        ids = sorted(os.listdir(base)) if os.path.isdir(base) else []
        rid = ids[-1] if ids else None
    return rid, (os.path.join(base, rid) if rid else None)


def load(root, rid):
    rid, d = req_dir(root, rid)
    if not rid or not os.path.isdir(d):
        raise SystemExit(f"request not found: {rid}")
    return d, load_json(os.path.join(d, "state.json"))


def log(d, st, line):
    with open(os.path.join(d, "record.md"), "a", encoding="utf-8", newline="\n") as f:
        f.write(f"\n### {st['stage']} {NAMES[st['stage']]} - {now()}\n{line}\n")
    save_json(os.path.join(d, "state.json"), st)


def rules_of(root):
    return load_json(os.path.join(kmg_dir(root), "rules.json"), {}) or {}


def profile_of(root):
    return (load_json(os.path.join(kmg_dir(root), "profile.json"), {}) or {}).get("answers", {})


def matches(path, patterns):
    p = path.replace("\\", "/")
    return any(fnmatch.fnmatch(p, g) or fnmatch.fnmatch("/" + p, "*" + g.lstrip("*")) or p == g or p.startswith(g.rstrip("*/") + "/") for g in patterns)


def docs_cfg(rules):
    return rules.get("documentation") or DEFAULT_DOCS


def in_scope(st, rules, f):
    return matches(f, st["scope"]) or matches(f, docs_cfg(rules)["paths"])


def sections(text):
    """Split markdown into {heading: body} for '## ' headings; comments and placeholders removed."""
    out, cur = {}, None
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    cleaned = {}
    for k, v in out.items():
        body = re.sub(r"<!--.*?-->", "", "\n".join(v), flags=re.S)
        cleaned[k] = "\n".join(l for l in body.split("\n") if not re.match(r"\s*(TODO|TBD|\.\.\.)\s*$", l, re.I)).strip()
    return cleaned


def missing_sections(path, template_path):
    want = list(sections(read(template_path)).keys())
    have = sections(read(path))
    bad = []
    for k in want:
        body = have.get(k, "")
        if len(re.sub(r"[\W_]+", "", body, flags=re.UNICODE)) < 20:
            bad.append(k)
    return bad


def template(name):
    return os.path.join(SKILL_DIR, "templates", name)


def slop_cfg(root):
    from .slop import config
    return config(root)


def ui_files(root, files):
    return [f for f in files if matches(f, slop_cfg(root).get("ui_globs", []))]


def scaffold(d, name, title):
    p = os.path.join(d, name)
    if not os.path.exists(p):
        write(p, read(template(name)).replace("{title}", title))
    return p


def backticked_paths(text):
    return [p for p in re.findall(r"`([^`\s]+\.[A-Za-z0-9]+)`", text) if "/" in p or p.endswith(".md")]


# ---------- commands
def cmd_new(root, args):
    kind = opt(args, "--kind", "fix")
    skip = {opt(args, f) for f in ("--kind", "--feature") if f in args}
    text = " ".join(a for a in args if not a.startswith("--") and a not in skip).strip()
    if not text:
        print('usage: request new "<verbatim request>" [--kind create-feature|update-feature|fix|chore]', file=sys.stderr)
        return 2
    if kind not in KINDS:
        print(f"unknown --kind {kind}; one of {KINDS}", file=sys.stderr)
        return 2
    ensure_kmg(root)
    onboarded = os.path.exists(os.path.join(kmg_dir(root), "profile.json"))
    rid = f"{now()[:10].replace('-', '')}-{now()[11:16].replace(':', '')}-{slug(text)}"
    d = os.path.join(kmg_dir(root), "requests", rid)
    os.makedirs(d, exist_ok=True)
    st = {"id": rid, "kind": kind, "stage": "R0", "created": now(), "text": text, "class": None, "scope": [], "layers": [], "baseline": None,
          "plan": None, "verify": None, "approvals": [], "residue": [], "history": [{"stage": "R0", "at": now()}]}
    if opt(args, "--feature"):
        st["feature"] = opt(args, "--feature")
    write(os.path.join(d, "record.md"), f"# Request {rid}  ({kind})\n\n## R0 Intake (verbatim)\n> {text}\n")
    if kind in FEATURE_KINDS:
        tpl = "plan-create-feature.md" if kind == "create-feature" else "plan-update-feature.md"
        write(os.path.join(d, "plan.md"), read(template(tpl)).replace("{title}", text))
    save_json(os.path.join(d, "state.json"), st)
    print(f"created {rid}  kind={kind}  (stage R0)")
    if kind in FEATURE_KINDS:
        print(f"plan scaffold: .kmg/requests/{rid}/plan.md  (fill it at R4; implementation starts only after the user approves the plan)")
    if not onboarded:
        print("WARNING: project not onboarded - run `kmg.py onboard` first; rules fall back to defaults.")
    print(f"next: request advance {rid} R1 --class {'FEATURE|MAJOR' if kind == 'create-feature' else 'PATCH|FEATURE|MAJOR'} --trigger \"why\"")
    return 0


def gate(root, st, d, target, args):
    rules, prof = rules_of(root), profile_of(root)
    kind = st.get("kind", "fix")
    feature = kind in FEATURE_KINDS
    if target == "R1":
        c, trig = (opt(args, "--class") or "").upper(), opt(args, "--trigger")
        if c not in CLASSES or not trig:
            return False, f"need --class {'|'.join(CLASSES)} and --trigger \"verbatim reason\""
        wf = (rules.get("workflows") or {}).get(kind)
        if wf and CLASSES.index(c) < CLASSES.index(wf["min_class"]):
            return False, f"{kind} requires class {wf['min_class']} or higher"
        if kind == "create-feature" and c in ("HOTFIX", "PATCH"):
            return False, "create-feature is FEATURE or MAJOR"
        st["class"], st["trigger"] = c, trig
        return True, f"class={c}: {trig}"
    if target == "R2":
        files, layers = opt(args, "--files"), opt(args, "--layers")
        if not files or not layers:
            return False, "need --files \"path1,path2\" (globs ok) and --layers domain,application,..."
        st["scope"] = [x.strip() for x in files.split(",") if x.strip()]
        st["layers"] = [x.strip() for x in layers.split(",") if x.strip()]
        txt = " ".join(st["scope"])
        if st["class"] in ("HOTFIX", "PATCH") and any(re.search(p, "/" + txt) for p in HARD_TRIGGER):
            return False, f"hard trigger: scope touches schema/permissions/project files, class must be FEATURE minimum (`request reopen {st['id']} --to R1`)"
        st["ui"] = bool(ui_files(root, st["scope"])) or "ui" in [l.lower() for l in st["layers"]]
        msg = ""
        if st["ui"] and feature:
            scaffold(d, "ui-brief.md", st["text"])
            msg = f"\nUI in scope: fill .kmg/requests/{st['id']}/ui-brief.md before R4 (UI_UX_WORKFLOW.md)"
        return True, f"scope={len(st['scope'])} entries; layers={st['layers']}; ui={st['ui']}{msg}"
    if target == "R3":
        r = run_verify(root, full="--full" in args, quiet=True)
        st["baseline"] = {"status": r["status"], "errors": r["counts"]["error"], "warnings": r["counts"]["warn"], "fingerprint": r["fingerprint"], "full": r["full"]}
        return True, f"baseline recorded: {r['status']} errors={r['counts']['error']} warnings={r['counts']['warn']} (delta reference)"
    if target == "R4":
        if feature:
            plan_path = os.path.join(d, "plan.md")
            tpl = template("plan-create-feature.md" if kind == "create-feature" else "plan-update-feature.md")
            bad = missing_sections(plan_path, tpl)
            if bad:
                return False, f"plan.md incomplete (each section needs real content): {bad}"
            text = read(plan_path)
            if kind == "update-feature":
                cur = sections(text).get("Current behavior", "")
                if not any(os.path.exists(os.path.join(root, p)) for p in backticked_paths(cur)):
                    return False, "update-feature: 'Current behavior' must cite at least one EXISTING file path in backticks (read from the tree)"
            docsec = sections(text).get("Documentation plan" if kind == "create-feature" else "Documentation to update", "")
            if not backticked_paths(docsec):
                return False, "the documentation section must list the doc paths in backticks (they are checked at R8)"
            if st.get("ui"):
                bad_ui = missing_sections(scaffold(d, "ui-brief.md", st["text"]), template("ui-brief.md"))
                if bad_ui:
                    return False, f"ui-brief.md incomplete (UI in scope; UI_UX_WORKFLOW.md): {bad_ui}"
            ap = opt(args, "--approved")
            if not ap:
                from .harness import approval_for
                ap = approval_for(root, st)
            if not ap or len(ap.strip()) < 3:
                return False, "show plan.md to the user; record their approval in their words: --approved \"<user approval>\" (never your own)"
            st["approvals"].append({"type": "plan", "by": "user", "words": ap, "at": now()})
            st["plan"] = f"plan.md ({len(text)} chars)"
            return True, f"plan complete and approved by the user: {ap}"
        plan = opt(args, "--plan", "")
        if len(plan.strip()) < 20:
            return False, "need --plan \"how it will be built, in dependency order (>= 20 chars)\""
        st["plan"] = plan
        return True, plan
    if target == "R5":
        st["start_fingerprint"] = tree_fingerprint(root)
        st["start_head"] = git_head(root)
        return True, (f"implementation started at {st['start_head']}\n"
                      f"anti-slop while writing (ANTI_SLOP.md): after each slice run `kmg.py request slop {st['id']}` "
                      f"(fast, no build/tests); R6 refuses slop errors before any build or test runs")
    if target == "R6":
        files = changed_since(root, st.get("start_head"))
        outside = [f for f in files if not in_scope(st, rules, f)]
        extra = opt(args, "--expand-scope")
        if outside and not extra:
            return False, f"{len(outside)} changed file(s) outside the declared scope, e.g. {outside[:5]}. Re-declare with --expand-scope \"reason\" or revert."
        if extra:
            st["scope"] += outside
            st["approvals"].append({"type": "scope-expansion", "reason": extra, "files": outside})
        prot = rules.get("protected_paths", [])
        touched = [f for f in files if matches(f, prot)]
        ap = opt(args, "--approved-protected")
        if touched and not ap:
            return False, f"protected paths touched {touched[:5]}: need --approved-protected \"user approval reason\""
        if touched:
            st["approvals"].append({"type": "protected-paths", "reason": ap, "files": touched})
        touched_ui = ui_files(root, files)
        if touched_ui and not st.get("ui"):
            st["ui"] = True
            if feature:
                return False, (f"UI files changed {touched_ui[:3]} but UI was not planned: fill ui-brief.md "
                               f"(`request reopen {st['id']} --to R3`, then R4 with the brief and the user's approval)")
        r = run_verify(root, full=True, quiet=False, attest=opt(args, "--attest"), slop_base=st.get("start_head"))
        if r["slop"]["errors"]:
            return False, f"anti-slop: {r['slop']['errors']} error(s) in what this request wrote (build and tests not run): fix them first (ANTI_SLOP.md)"
        if r["status"] not in ("PASS", "ATTESTED"):
            return False, f"verify {r['status']}: fix and re-run from this stage (never 'until green'); if the toolchain ran elsewhere, pass --attest \"where, what, numbers\""
        base = (st.get("baseline") or {}).get("warnings", 0)
        if r["counts"]["warn"] > base and not opt(args, "--accept-residue"):
            return False, f"warnings grew {base} -> {r['counts']['warn']}: fix or --accept-residue \"owner + expiry\""
        if opt(args, "--accept-residue"):
            st["residue"].append(opt(args, "--accept-residue"))
        st["verify"] = {"status": r["status"], "fingerprint": r["fingerprint"], "warnings": r["counts"]["warn"], "toolchain": r["toolchain"], "at": r["at"], "stage": "R6",
                        "code_fingerprint": tree_fingerprint(root, docs_cfg(rules)["paths"])}
        extra_msg = ""
        if feature and not os.path.exists(os.path.join(d, "review.md")):
            write(os.path.join(d, "review.md"), read(template("review-feature.md")).replace("{title}", st["text"]))
            extra_msg = f"\nreview scaffold: .kmg/requests/{st['id']}/review.md (review the diff against plan.md, fill every section)"
        if st.get("ui") and feature:
            scaffold(d, "ui-review.md", st["text"])
            extra_msg += f"\nUI review scaffold: .kmg/requests/{st['id']}/ui-review.md (screenshots go to .kmg/temp/ui/{st['id']}/)"
        return True, f"verify {r['status']} (full) tree={r['fingerprint']} warnings={r['counts']['warn']} (baseline {base}){extra_msg}"
    if target == "R7":
        if (st.get("verify") or {}).get("code_fingerprint") != tree_fingerprint(root, docs_cfg(rules)["paths"]):
            return False, "code changed since R6 verify (documentation edits are allowed): re-run from R6"
        need_sec = st["class"] in ("FEATURE", "MAJOR") and "Only on request" not in str(prof.get("security_review", ""))
        sec = opt(args, "--security")
        if need_sec and not sec:
            return False, "FEATURE/MAJOR needs --security \"authz, isolation, secrets, validation: what was checked\""
        if feature:
            bad = missing_sections(os.path.join(d, "review.md"), template("review-feature.md"))
            if bad:
                return False, f"review.md incomplete (write 'none found' only after checking): {bad}"
            if st.get("ui"):
                bad = missing_sections(scaffold(d, "ui-review.md", st["text"]), template("ui-review.md"))
                if bad:
                    return False, f"ui-review.md incomplete (states, widths, RTL, evidence or UNVERIFIED named): {bad}"
            st["review"] = "review.md complete" + (" + ui-review.md complete" if st.get("ui") else "")
        else:
            review = opt(args, "--review", "")
            if len(review.strip()) < 10:
                return False, "need --review \"findings: defects/gaps/decisions and how each was handled\""
            slop = opt(args, "--slop", "")
            if len(slop.strip()) < 10:
                return False, "need --slop \"anti-slop review of the diff (ANTI_SLOP.md section 4): what was checked, what was removed\""
            if st.get("ui") and len((opt(args, "--ui") or "").strip()) < 10:
                return False, "UI changed: need --ui \"states checked, widths, RTL/text length, evidence path or UNVERIFIED\""
            st["review"] = review
            st["slop_review"] = slop
            st["ui_review"] = opt(args, "--ui")
        st["security"] = sec
        return True, f"review: {st['review']}\nsecurity: {sec or 'n/a'}"
    if target == "R8":
        files = changed_since(root, st.get("start_head"))
        dcfg = docs_cfg(rules)
        docs = [f for f in files if matches(f, dcfg["paths"])]
        if feature:
            plan_text = read(os.path.join(d, "plan.md"))
            secname = "Documentation plan" if kind == "create-feature" else "Documentation to update"
            promised = backticked_paths(sections(plan_text).get(secname, ""))
            missing = [p for p in promised if p not in files]
            if missing:
                return False, f"documentation promised in the plan was not written/updated: {missing}"
            if kind == "create-feature" and not any(not existed_at(root, st["start_head"], f) for f in docs if st.get("start_head")):
                return False, "create-feature must add at least one NEW document (feature design/guide) under the docs paths"
            cl = dcfg.get("changelog")
            if cl and cl not in files:
                return False, f"add the build-log/changelog entry: {cl} was not updated"
            note = "docs: " + ", ".join(docs[:8])
        else:
            dn = opt(args, "--docs-note", "")
            if not docs and len(dn.strip()) < 10:
                return False, "no doc changed: update the relevant document or give --docs-note \"why no documentation is affected\""
            note = ("docs: " + ", ".join(docs[:8])) if docs else f"no doc change: {dn}"
        r = run_verify(root, full=True, quiet=False, attest=opt(args, "--attest"), slop_base=st.get("start_head"))
        if r["slop"]["errors"]:
            return False, f"anti-slop: {r['slop']['errors']} error(s) after documentation (docs are judged too): fix and re-run this stage"
        if r["status"] not in ("PASS", "ATTESTED"):
            return False, f"final verify {r['status']} after documentation: fix and re-run this stage (or --attest)"
        st["verify"] = {"status": r["status"], "fingerprint": r["fingerprint"], "warnings": r["counts"]["warn"], "toolchain": r["toolchain"], "at": r["at"], "stage": "R8"}
        return True, note
    if target == "R9":
        from .certify import run_certify
        res = run_certify(root, st["id"], quiet=False)
        if res["decision"] not in ("CERTIFIED", "CERTIFIED_WITH_RESIDUE"):
            return False, f"certification {res['decision']}"
        st["certification"] = res["decision"]
        return True, f"decision={res['decision']}"
    if target == "R10":
        done, imp, rem = opt(args, "--done"), opt(args, "--improved"), opt(args, "--remaining")
        if not (done and imp and rem):
            return False, "need --done \"...\" --improved \"...\" --remaining \"...\" (تم إنجازه / تم تحسينه / المتبقي)"
        if (st.get("verify") or {}).get("fingerprint") != tree_fingerprint(root):
            return False, "tree changed after final verification: re-run from R8"
        from .slop import judge_text
        bad = [f for f in judge_text(root, "\n".join((done, imp, rem)), "closing report") if f["severity"] == "error"]
        if bad:
            return False, "closing report has slop (say the concrete thing, with its evidence): " + "; ".join(f"{f['check']}: {f['message']}" for f in bad[:3])
        st["closing"] = {"done": done, "improved": imp, "remaining": rem}
        return True, f"تم إنجازه: {done}\nتم تحسينه: {imp}\nالمتبقي: {rem}"
    return False, "unknown stage"


def cmd_advance(root, args):
    pos = [a for a in args if not a.startswith("--") and a not in {opt(args, f) for f in ("--class", "--trigger", "--files", "--layers", "--plan", "--approved", "--expand-scope", "--approved-protected", "--accept-residue", "--review", "--security", "--docs-note", "--done", "--improved", "--remaining", "--attest", "--slop", "--ui")}]
    rid, target = (pos[0], pos[1]) if len(pos) >= 2 else (None, pos[0] if pos else None)
    if target not in STAGES:
        print("usage: request advance <id> <R1..R10> [options]", file=sys.stderr)
        return 2
    d, st = load(root, rid)
    cur = STAGES.index(st["stage"])
    if STAGES.index(target) != cur + 1:
        print(f"stage order is fixed: request is at {st['stage']}, next is {STAGES[min(cur + 1, 10)]} (cannot jump to {target})", file=sys.stderr)
        return 1
    ok, msg = gate(root, st, d, target, args)
    if not ok:
        print(f"GATE RED at {target} {NAMES[target]}: {msg}")
        return 1
    st["stage"] = target
    st["history"].append({"stage": target, "at": now()})
    log(d, st, msg)
    print(f"{st['id']}: {target} {NAMES[target]} OK\n  " + msg.replace("\n", "\n  "))
    if target == "R10":
        print("CLOSED.")
    else:
        nxt = STAGES[STAGES.index(target) + 1]
        print(f"next: {nxt} {NAMES[nxt]}")
    return 0


def cmd_reopen(root, args):
    pos = [a for a in args if not a.startswith("--") and a != opt(args, "--to")]
    d, st = load(root, pos[0] if pos else None)
    to = opt(args, "--to", "R5")
    if to not in STAGES:
        print(f"unknown stage {to}", file=sys.stderr)
        return 2
    st["stage"] = to
    st["history"].append({"stage": to, "at": now(), "reopened": True})
    if STAGES.index(to) <= STAGES.index("R8"):
        st["verify"] = None
    log(d, st, f"reopened to {to}")
    print(f"{st['id']} reopened at {to}")
    return 0


def cmd_check(root, args):
    """Validate plan.md / review.md completeness without advancing."""
    d, st = load(root, args[0] if args and not args[0].startswith("--") else None)
    if st.get("kind") not in FEATURE_KINDS:
        print("not a feature request: no plan/review files")
        return 0
    tpl_plan = template("plan-create-feature.md" if st["kind"] == "create-feature" else "plan-update-feature.md")
    for name, tpl in (("plan.md", tpl_plan), ("ui-brief.md", template("ui-brief.md")), ("review.md", template("review-feature.md")), ("ui-review.md", template("ui-review.md"))):
        p = os.path.join(d, name)
        if not os.path.exists(p):
            print(f"{name}: not created yet")
            continue
        bad = missing_sections(p, tpl)
        print(f"{name}: {'COMPLETE' if not bad else 'INCOMPLETE ' + str(bad)}")
    return 0


def cmd_status(root, args):
    d, st = load(root, args[0] if args else None)
    print(f"{st['id']}  kind={st.get('kind')} stage={st['stage']} {NAMES[st['stage']]}  class={st['class']}")
    print(f"  request: {st['text']}")
    print(f"  scope: {len(st['scope'])} entries  layers: {st['layers']}")
    if st.get("baseline"):
        print(f"  baseline: {st['baseline']['status']} errors={st['baseline']['errors']} warnings={st['baseline']['warnings']}")
    if st.get("verify"):
        print(f"  verify({st['verify'].get('stage')}): {st['verify']['status']} tree={st['verify']['fingerprint']} fresh={st['verify']['fingerprint'] == tree_fingerprint(root)}")
    print("  stages: " + " ".join(f"{s}{'*' if STAGES.index(s) <= STAGES.index(st['stage']) else ''}" for s in STAGES))
    return 0


def cmd_slop(root, args):
    """Anti-slop on what this request wrote so far (lines added since R5). Run it after each slice, before any build or test."""
    from .slop import scan, report
    d, st = load(root, args[0] if args and not args[0].startswith("--") else None)
    if not st.get("start_head"):
        print("request has not reached R5 (no start commit): judging lines added since HEAD")
    findings = scan(root, base=st.get("start_head"))
    errors = report(findings, f"request {st['id']}: lines added since {(st.get('start_head') or 'HEAD')[:10]}")
    st.setdefault("slop_runs", []).append({"at": now(), "errors": errors, "warnings": sum(1 for f in findings if f["severity"] == "warn")})
    save_json(os.path.join(d, "state.json"), st)
    return 1 if errors else 0


def cmd_list(root, args):
    base = os.path.join(kmg_dir(root), "requests")
    for rid in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        st = load_json(os.path.join(base, rid, "state.json"), {})
        print(f"{rid}  {st.get('kind')}  {st.get('stage')}  {st.get('class')}")
    return 0


def command(root, args):
    if not args:
        print("usage: request <new|advance|status|list|reopen|check|slop> ...", file=sys.stderr)
        return 2
    fn = {"new": cmd_new, "advance": cmd_advance, "status": cmd_status, "list": cmd_list, "reopen": cmd_reopen, "check": cmd_check, "slop": cmd_slop}.get(args[0])
    if not fn:
        print(f"unknown subcommand {args[0]}", file=sys.stderr)
        return 2
    return fn(root, args[1:])
