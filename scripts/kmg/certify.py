# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Senior Monitor engine: independent post-work certification against the CURRENT tree. Never rubber-stamps."""
import fnmatch, os, re, sys
from .util import kmg_dir, load_json, save_json, now, tree_fingerprint, changed_since, find_root, iter_files, rel, run

STRAY = [r"^gate.*\.txt$", r"^probe.*\.txt$", r"^scratch.*\.txt$", r"^output.*\.txt$", r"^curl-dump", r"-dump\.json$", r"^tmp-"]


IMAGES = (".png", ".jpg", ".jpeg", ".webp")


def ui_evidence(root, st, rules):
    """Screenshots of the changed UI in .kmg/temp/ui/<request>/, taken after implementation started (R5)."""
    from .slop import config
    policy = str(config(root).get("ui_evidence", "Required (UNVERIFIED if no tool)"))
    if policy.lower().startswith("optional"):
        return "ui-evidence", "PASS", "policy: optional"
    d = os.path.join(kmg_dir(root), "temp", "ui", st["id"])
    started = next((h["at"] for h in st.get("history", []) if h["stage"] == "R5"), None)
    shots = []
    if os.path.isdir(d):
        import datetime
        t0 = datetime.datetime.strptime(started, "%Y-%m-%d %H:%M:%S").timestamp() if started else 0
        shots = [f for f in os.listdir(d) if f.lower().endswith(IMAGES) and os.path.getmtime(os.path.join(d, f)) >= t0]
    if shots:
        return "ui-evidence", "PASS", f"{len(shots)} screenshot(s) after R5 in .kmg/temp/ui/{st['id']}/"
    state = "FAIL" if policy.lower().startswith("required strictly") else "RESIDUE"
    return "ui-evidence", state, f"UI changed but no screenshot after R5 in .kmg/temp/ui/{st['id']}/: UNVERIFIED visually"


def run_certify(root, rid=None, quiet=False, skip_tests=False):
    checks = []

    def add(area, state, detail):  # state: PASS | FAIL | BLOCKED | RESIDUE
        checks.append({"area": area, "state": state, "detail": detail})

    add("repository", "PASS" if os.path.exists(os.path.join(root, ".git")) else "BLOCKED", f"root={root}")
    onboarded = os.path.exists(os.path.join(kmg_dir(root), "profile.json"))
    add("onboarding", "PASS" if onboarded else "BLOCKED", "profile.json present" if onboarded else "run `kmg.py onboard`")
    rules = load_json(os.path.join(kmg_dir(root), "rules.json"), {}) or {}
    fp = tree_fingerprint(root)
    ev = load_json(os.path.join(kmg_dir(root), "temp", "verify-full.json"))
    if not ev:
        add("verification", "BLOCKED", "no full verify evidence: run `kmg.py verify --full`")
    elif ev["fingerprint"] != fp:
        add("verification", "FAIL", f"evidence is stale (verified tree {ev['fingerprint']} != current {fp}): re-run verify --full")
    elif ev["status"] not in ("PASS", "ATTESTED"):
        add("verification", "FAIL", f"verify {ev['status']} errors={ev['counts']['error']}")
    else:
        steps = ev.get("toolchain", {}).get("steps", {})
        if ev["status"] == "ATTESTED":
            add("toolchain", "RESIDUE", "ATTESTED, not machine-verified: " + ev["toolchain"].get("attestation", ""))
        elif skip_tests or "test" not in steps:
            add("tests", "BLOCKED", "tests did not run in the verified evidence")
        else:
            add("tests", "PASS" if steps["test"] == "PASS" else "FAIL", f"test={steps['test']}")
        add("verification", "PASS", f"fresh, tree={fp}, warnings={ev['counts']['warn']}")
        if ev["counts"]["warn"]:
            add("residue", "RESIDUE", f"{ev['counts']['warn']} warning(s) tracked as residue")
    st = None
    if rid:
        d = os.path.join(kmg_dir(root), "requests", rid)
        st = load_json(os.path.join(d, "state.json"))
        if not st:
            add("request", "FAIL", f"request {rid} not found")
    if st:
        from .requests import STAGES
        if STAGES.index(st["stage"]) < STAGES.index("R8"):
            add("lifecycle", "FAIL", f"request is at {st['stage']}; plan, implement, verify, review and document (R8) must be complete before certification")
        else:
            add("lifecycle", "PASS", f"stage {st['stage']}")
        from .requests import in_scope, matches
        files = changed_since(root, st.get("start_head"))
        outside = [f for f in files if not in_scope(st, rules, f)]
        add("scope", "FAIL" if outside else "PASS", f"{len(outside)} file(s) outside scope {outside[:5]}" if outside else f"{len(files)} changed file(s) all inside scope")
        prot = rules.get("protected_paths", [])
        touched = [f for f in files if matches(f, prot)]
        approved = any(a["type"] == "protected-paths" for a in st["approvals"])
        if touched:
            add("protected-paths", "PASS" if approved else "FAIL", f"{touched[:5]} approved={approved}")
        if st.get("kind") in ("create-feature", "update-feature"):
            add("plan-approval", "PASS" if any(a["type"] == "plan" for a in st["approvals"]) else "FAIL", "user approved the plan" if any(a["type"] == "plan" for a in st["approvals"]) else "no recorded user approval of the plan")
        slop_ev = (ev or {}).get("slop") or {}
        if ev and slop_ev.get("base") in (None, "HEAD") and st.get("start_head"):
            add("anti-slop", "FAIL", "verify evidence judged only uncommitted lines (base HEAD): re-run R8 so the whole request is judged")
        elif ev:
            add("anti-slop", "FAIL" if slop_ev.get("errors") else ("RESIDUE" if slop_ev.get("warnings") else "PASS"),
                f"lines added since {str(slop_ev.get('base'))[:10]}: errors={slop_ev.get('errors', '?')} warnings={slop_ev.get('warnings', '?')}")
        if st.get("ui"):
            add(*ui_evidence(root, st, rules))
        if st["class"] in ("FEATURE", "MAJOR"):
            add("security-review", "PASS" if st.get("security") else "FAIL", "recorded" if st.get("security") else "missing for FEATURE/MAJOR")
            add("baseline", "PASS" if st.get("baseline") else "FAIL", "recorded" if st.get("baseline") else "no baseline: delta cannot be shown")
    stray = [rel(root, f) for f in iter_files(root) if any(re.search(p, os.path.basename(f)) for p in STRAY)]
    add("scratch-isolation", "FAIL" if stray else "PASS", f"stray: {stray[:5]}" if stray else "no scratch artifacts outside .kmg/temp")
    states = {c["state"] for c in checks}
    decision = "REWORK_REQUIRED" if "FAIL" in states else "BLOCKED" if "BLOCKED" in states else "CERTIFIED_WITH_RESIDUE" if "RESIDUE" in states else "CERTIFIED"
    res = {"at": now(), "request": rid, "decision": decision, "checks": checks}
    save_json(os.path.join(kmg_dir(root), "temp", "certify.json"), res)
    if not quiet:
        print(f"SENIOR MONITOR: {decision}")
        for c in checks:
            print(f"  [{c['state']:8}] {c['area']:18} {c['detail']}")
    return res


def command(root, args):
    rid = args[args.index("--request") + 1] if "--request" in args else None
    res = run_certify(root, rid, skip_tests="--skip-tests" in args)
    return {"CERTIFIED": 0, "CERTIFIED_WITH_RESIDUE": 0, "REWORK_REQUIRED": 1, "BLOCKED": 3}[res["decision"]]
