# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Harness: a long-running project is a list of features that start failing and become passing only on evidence.

State lives in .kmg/harness/: features.json (the list), progress.md (handoff log), harness.json (init + smoke commands),
evidence/ (files that prove a feature or a smoke run). The list is approved once by the user; its titles and steps are then
locked by a hash, so an agent can mark progress but cannot rewrite what "done" means. See HARNESS.md."""
import hashlib, json, os, re, shutil, sys
from .util import kmg_dir, load_json, save_json, read, write, now, run, git_head

STATUSES = ("failing", "in_progress", "passing", "blocked")


def hdir(root):
    return os.path.join(kmg_dir(root), "harness")


def paths(root):
    d = hdir(root)
    return {"dir": d, "features": os.path.join(d, "features.json"), "progress": os.path.join(d, "progress.md"),
            "config": os.path.join(d, "harness.json"), "evidence": os.path.join(d, "evidence")}


def opt(args, name, default=None):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else default


def load(root):
    p = paths(root)
    data = load_json(p["features"])
    if data is None:
        raise SystemExit("no harness here: run `kmg.py harness init --goal \"...\"` first")
    return data


def save(root, data):
    save_json(paths(root)["features"], data)


def lock_hash(data):
    """Hash of what 'done' means: ids, titles and steps of every feature. Status and evidence are not part of it."""
    core = [{"id": f["id"], "title": f["title"], "steps": f["steps"]} for f in data["features"]]
    return hashlib.sha256(json.dumps(core, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def find(data, fid):
    for f in data["features"]:
        if f["id"].lower() == fid.lower():
            return f
    raise SystemExit(f"unknown feature {fid}; see `harness status`")


def progress(root, line):
    p = paths(root)["progress"]
    with open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(f"\n### {now()}\n{line}\n")


def dirty(root):
    code, out = run(["git", "status", "--porcelain", "--untracked-files=normal"], cwd=root)
    return [l[3:] for l in out.splitlines() if code == 0 and l.strip() and ".kmg/" not in l[3:]]


# ---------- commands
def cmd_init(root, args):
    goal = opt(args, "--goal")
    if not goal:
        print('usage: harness init --goal "<what the project must become>" [--features seed.json]', file=sys.stderr)
        return 2
    p = paths(root)
    if os.path.exists(p["features"]):
        print("harness already initialised (features.json exists); nothing changed")
        return 1
    os.makedirs(p["evidence"], exist_ok=True)
    features = []
    seed = opt(args, "--features")
    if seed:
        features = load_json(seed, None)
        if not isinstance(features, list):
            print("--features must be a JSON array of {title, steps, area?, priority?}", file=sys.stderr)
            return 2
    data = {"version": 1, "goal": goal, "created": now(), "approved": None, "features": []}
    for item in features:
        add_feature(data, item["title"], item["steps"], item.get("area", ""), item.get("priority"))
    save(root, data)
    tpl = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "templates")
    for name, dest in (("harness.json", p["config"]), ("harness-init.ps1", os.path.join(p["dir"], "init.ps1")), ("harness-init.sh", os.path.join(p["dir"], "init.sh"))):
        if os.path.exists(os.path.join(tpl, name)):
            shutil.copyfile(os.path.join(tpl, name), dest)
    write(p["progress"], f"# Progress: {goal}\n\nOne entry per session. Newest last. Read the last entry before doing anything.\n")
    progress(root, f"Harness created with {len(data['features'])} feature(s). Not approved yet: show the list to the user (`harness status`), then `harness approve --words \"<their words>\"`.")
    print(f"harness ready in .kmg/harness/  features={len(data['features'])}  approved=no")
    print("next: add features (`harness add`), show the list to the user, then `harness approve`.")
    return 0


def add_feature(data, title, steps, area="", priority=None):
    steps = [s.strip() for s in (steps.split("|") if isinstance(steps, str) else steps) if str(s).strip()]
    if len(title.strip()) < 5 or len(steps) < 2:
        raise SystemExit("a feature needs a title (5+ chars) and at least 2 verifiable steps (separate with |)")
    n = len(data["features"]) + 1
    fid = f"F{n:03d}"
    data["features"].append({"id": fid, "title": title.strip(), "area": area, "priority": priority if priority is not None else n,
                             "steps": steps, "status": "failing", "evidence": [], "notes": []})
    return fid


def cmd_add(root, args):
    data = load(root)
    if data["approved"]:
        print("the list is approved and locked: use `harness amend` with the user's words to change what a feature means; new features need `harness amend --new`", file=sys.stderr)
        return 1
    title, steps = opt(args, "--title"), opt(args, "--steps")
    if not title or not steps:
        print('usage: harness add --title "<what the user can do>" --steps "step 1|step 2|..." [--area x] [--priority n]', file=sys.stderr)
        return 2
    pr = opt(args, "--priority")
    fid = add_feature(data, title, steps, opt(args, "--area", ""), int(pr) if pr else None)
    save(root, data)
    print(f"added {fid}")
    return 0


def cmd_approve(root, args):
    data = load(root)
    words = opt(args, "--words")
    if not words or len(words.strip()) < 3:
        print('usage: harness approve --words "<the user\'s own approval>" (never your own)', file=sys.stderr)
        return 2
    if not data["features"]:
        print("the list is empty", file=sys.stderr)
        return 1
    data["approved"] = {"by": "user", "words": words, "at": now(), "hash": lock_hash(data)}
    save(root, data)
    progress(root, f"List approved by the user ({len(data['features'])} features, lock {data['approved']['hash']}): {words}")
    print(f"approved; lock={data['approved']['hash']}. Features run without per-feature plan approval (`request new --feature <id>`).")
    return 0


def cmd_amend(root, args):
    data = load(root)
    words = opt(args, "--words")
    if not words or len(words.strip()) < 3:
        print('usage: harness amend <id>|--new --title ... --steps ... --words "<the user\'s words>"', file=sys.stderr)
        return 2
    title, steps = opt(args, "--title"), opt(args, "--steps")
    if "--new" in args:
        fid = add_feature(data, title or "", steps or "", opt(args, "--area", ""))
        what = f"added {fid}"
    else:
        pos = [a for a in args if not a.startswith("--") and a not in (title, steps, words, opt(args, "--area"))]
        if not pos:
            print("which feature? harness amend <id> ...", file=sys.stderr)
            return 2
        f = find(data, pos[0])
        if title:
            f["title"] = title.strip()
        if steps:
            f["steps"] = [s.strip() for s in steps.split("|") if s.strip()]
        if f["status"] == "passing":
            f["status"], f["notes"] = "failing", f["notes"] + [f"{now()}: reopened by amend"]
        fid, what = f["id"], f"changed {f['id']}"
    data["approved"] = {"by": "user", "words": words, "at": now(), "hash": lock_hash(data)}
    save(root, data)
    progress(root, f"Amended with the user's words ({what}): {words}")
    print(f"{what}; lock={data['approved']['hash']}")
    return 0


def cmd_status(root, args):
    data = load(root)
    lock = data.get("approved")
    ok = lock and lock["hash"] == lock_hash(data)
    counts = {s: sum(1 for f in data["features"] if f["status"] == s) for s in STATUSES}
    print(f"goal: {data['goal']}\napproved: {'yes, lock intact' if ok else ('NO - LOCK BROKEN (list edited by hand)' if lock else 'no')}   " + "  ".join(f"{k}={v}" for k, v in counts.items()))
    for f in sorted(data["features"], key=lambda x: x["priority"]):
        mark = {"failing": "[ ]", "in_progress": "[~]", "passing": "[x]", "blocked": "[!]"}[f["status"]]
        extra = f"  ({f.get('blocked_by')})" if f["status"] == "blocked" else ""
        print(f"{mark} {f['id']}  {f['title']}{extra}")
    return 0


def cmd_next(root, args):
    data = load(root)
    if not data["approved"]:
        print("the list is not approved yet: show it to the user and run `harness approve --words ...`")
        return 1
    cur = [f for f in data["features"] if f["status"] == "in_progress"]
    if cur:
        f = cur[0]
        print(f"CONTINUE {f['id']}: {f['title']}")
    else:
        todo = sorted((f for f in data["features"] if f["status"] == "failing"), key=lambda x: x["priority"])
        if not todo:
            print("nothing failing: every feature is passing or blocked. Run `harness check` and report.")
            return 0
        f = todo[0]
        if "--start" in args:
            f["status"] = "in_progress"
            save(root, data)
            progress(root, f"Started {f['id']}: {f['title']}")
        print(f"NEXT {f['id']}: {f['title']}" + ("" if "--start" in args else "   (add --start to take it)"))
    print("steps to prove (end to end, on the running system):")
    for i, s in enumerate(f["steps"], 1):
        print(f"  {i}. {s}")
    print(f"then: request new \"...\" --kind create-feature --feature {f['id']}   ...   harness pass {f['id']} --evidence <file>")
    last = read(paths(root)["progress"]).strip().split("### ")[-1]
    print("\nlast progress entry:\n### " + last[:900])
    return 0


def os_key():
    return "windows" if os.name == "nt" else "posix"


def cmd_smoke(root, args):
    p = paths(root)
    cfg = load_json(p["config"], {}) or {}
    checks = cfg.get("smoke", [])
    if not checks:
        print("no smoke checks configured in .kmg/harness/harness.json (smoke: [{name, windows|posix, timeout}])")
        return 1
    results, ok = [], True
    for c in checks:
        cmd = c.get(os_key())
        if not cmd:
            results.append({"name": c["name"], "status": "skipped", "why": f"no {os_key()} command"})
            continue
        code, out = run(["powershell", "-NoProfile", "-Command", cmd] if os.name == "nt" else ["bash", "-lc", cmd], cwd=root, timeout=int(c.get("timeout", 600)))
        passed = code == 0
        ok = ok and passed
        results.append({"name": c["name"], "status": "pass" if passed else "fail", "exit": code, "tail": out.strip()[-600:]})
        print(f"{'PASS' if passed else 'FAIL'}  {c['name']}" + ("" if passed else f"  (exit {code})"))
    os.makedirs(p["evidence"], exist_ok=True)
    name = f"smoke-{now().replace(' ', '-').replace(':', '')}.json"
    save_json(os.path.join(p["evidence"], name), {"at": now(), "head": git_head(root), "ok": ok, "results": results})
    print(f"evidence: .kmg/harness/evidence/{name}")
    return 0 if ok else 1


def latest_smoke(root):
    ev = paths(root)["evidence"]
    files = sorted(f for f in os.listdir(ev) if f.startswith("smoke-")) if os.path.isdir(ev) else []
    return (files[-1], load_json(os.path.join(ev, files[-1]), {})) if files else (None, None)


def cmd_pass(root, args):
    data = load(root)
    pos = [a for a in args if not a.startswith("--") and a != opt(args, "--evidence") and a != opt(args, "--note")]
    if not pos:
        print("usage: harness pass <id> --evidence <file>[,<file>] [--note \"...\"]", file=sys.stderr)
        return 2
    f = find(data, pos[0])
    lock = data.get("approved")
    if not lock or lock["hash"] != lock_hash(data):
        print("RED: the approved list was changed outside `harness amend`; restore it or get the user's words and amend")
        return 1
    ev = [e for e in (opt(args, "--evidence", "") or "").split(",") if e.strip()]
    if not ev:
        print("RED: a feature becomes passing only on evidence from the running system (screenshot, log, response, report file)")
        return 1
    found = []
    for e in ev:
        full = e if os.path.isabs(e) else os.path.join(root, e)
        if not os.path.isfile(full) or os.path.getsize(full) == 0:
            print(f"RED: evidence file missing or empty: {e}")
            return 1
        found.append({"file": e.replace("\\", "/"), "sha256": hashlib.sha256(open(full, "rb").read()).hexdigest()[:16]})
    cfg = load_json(paths(root)["config"], {}) or {}
    if cfg.get("smoke") and not cfg.get("allow_pass_without_smoke"):
        name, sm = latest_smoke(root)
        if not sm or not sm.get("ok"):
            print("RED: the latest smoke run is missing or failing: run `harness smoke` on the running system first")
            return 1
    left = dirty(root)
    if left and "--allow-dirty" not in args:
        print(f"RED: uncommitted changes outside .kmg ({len(left)}, e.g. {left[:3]}): commit first so the evidence is tied to a commit")
        return 1
    f["status"], f["evidence"] = "passing", f["evidence"] + [{"at": now(), "head": git_head(root), "files": found, "note": opt(args, "--note", "")}]
    save(root, data)
    progress(root, f"{f['id']} PASSING with evidence {[x['file'] for x in found]} at {git_head(root)}")
    print(f"{f['id']} passing")
    return 0


def cmd_fail(root, args):
    data = load(root)
    pos = [a for a in args if not a.startswith("--") and a != opt(args, "--note")]
    f = find(data, pos[0]) if pos else None
    if not f or not opt(args, "--note"):
        print('usage: harness fail <id> --note "what broke and where"', file=sys.stderr)
        return 2
    f["status"] = "failing"
    f["notes"].append(f"{now()}: {opt(args, '--note')}")
    save(root, data)
    progress(root, f"{f['id']} back to failing: {opt(args, '--note')}")
    print(f"{f['id']} failing")
    return 0


def cmd_block(root, args):
    data = load(root)
    pos = [a for a in args if not a.startswith("--") and a != opt(args, "--by")]
    f = find(data, pos[0]) if pos else None
    if not f or not opt(args, "--by"):
        print('usage: harness block <id> --by "what is missing and who can provide it"', file=sys.stderr)
        return 2
    f["status"], f["blocked_by"] = "blocked", opt(args, "--by")
    save(root, data)
    progress(root, f"{f['id']} BLOCKED: {f['blocked_by']}")
    print(f"{f['id']} blocked; the next feature can start")
    return 0


def cmd_handoff(root, args):
    done, nxt, state = opt(args, "--done"), opt(args, "--next"), opt(args, "--state")
    if not (done and nxt and state):
        print('usage: harness handoff --done "..." --state "what runs / what does not" --next "the first thing the next session does"', file=sys.stderr)
        return 2
    left = dirty(root)
    progress(root, f"HANDOFF at {git_head(root)}  uncommitted={len(left)}\n- done: {done}\n- state: {state}\n- next: {nxt}")
    print("handoff written to .kmg/harness/progress.md")
    if left:
        print(f"WARNING: {len(left)} uncommitted file(s) left behind (e.g. {left[:3]}). A session ends on a clean tree: commit or revert.")
        return 1
    return 0


def cmd_check(root, args):
    data = load(root)
    bad = []
    lock = data.get("approved")
    if not lock:
        bad.append("list not approved")
    elif lock["hash"] != lock_hash(data):
        bad.append("approved list was edited outside `harness amend` (titles or steps changed)")
    if sum(1 for f in data["features"] if f["status"] == "in_progress") > 1:
        bad.append("more than one feature in progress: finish or block one")
    for f in data["features"]:
        if f["status"] == "passing":
            if not f["evidence"]:
                bad.append(f"{f['id']} passing without evidence")
            for e in f["evidence"][-1:]:
                for x in e["files"]:
                    full = os.path.join(root, x["file"])
                    if not os.path.isfile(full):
                        bad.append(f"{f['id']} evidence file gone: {x['file']}")
    for b in bad:
        print("RED  " + b)
    if not bad:
        print("harness check OK")
    return 1 if bad else 0


COMMANDS = {"init": cmd_init, "add": cmd_add, "approve": cmd_approve, "amend": cmd_amend, "status": cmd_status, "next": cmd_next,
            "smoke": cmd_smoke, "pass": cmd_pass, "fail": cmd_fail, "block": cmd_block, "handoff": cmd_handoff, "check": cmd_check}


def approval_for(root, st):
    """Fast lane: a request linked to an approved feature needs no separate plan approval (the user approved the list)."""
    fid = st.get("feature")
    if not fid:
        return None
    data = load_json(paths(root)["features"])
    lock = (data or {}).get("approved")
    if not lock or lock["hash"] != lock_hash(data):
        return None
    if not any(f["id"] == fid for f in data["features"]):
        return None
    return f"feature list approved by the user ({lock['words']})"


def command(root, args):
    if not args or args[0] not in COMMANDS:
        print("harness <" + "|".join(COMMANDS) + ">  (see HARNESS.md)", file=sys.stderr)
        return 2
    return COMMANDS[args[0]](root, args[1:])
