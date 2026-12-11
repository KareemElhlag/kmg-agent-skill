# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""External skills: third-party or tool skills (shadcn, a database tool, ...) that KMG points to but does not own.
Each lives in skills/external/<name>/ with a SKILL.md, and is listed in skills/external/registry.json with its source, the
version it was written against, when to use it, and a hash of its folder, so a silent edit is visible (`skills check`)."""
import hashlib, os, shutil, sys
from .util import load_json, save_json, read, now

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(SKILL_DIR, "skills", "external")
REG = os.path.join(BASE, "registry.json")


def opt(args, name, default=None):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else default


def folder_hash(path):
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(path):
        dns.sort()
        for fn in sorted(fns):
            full = os.path.join(dp, fn)
            h.update(os.path.relpath(full, path).replace("\\", "/").encode("utf-8"))
            h.update(open(full, "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def registry():
    return load_json(REG, {"version": 1, "skills": []})


def cmd_list(args):
    reg = registry()
    if not reg["skills"]:
        print("no external skills registered")
    for s in reg["skills"]:
        print(f"{'on ' if s.get('enabled', True) else 'off'}  {s['name']:<14} v={s.get('version', '?'):<10} use when: {s['when']}")
    return 0


def cmd_check(args):
    bad = 0
    for s in registry()["skills"]:
        d = os.path.join(BASE, s["name"])
        if not os.path.isfile(os.path.join(d, "SKILL.md")):
            print(f"RED  {s['name']}: SKILL.md missing")
            bad += 1
        elif folder_hash(d) != s["hash"]:
            print(f"RED  {s['name']}: folder changed since it was registered (run `skills add {s['name']} --refresh` after reviewing the change)")
            bad += 1
    print("skills check OK" if not bad else f"{bad} problem(s)")
    return 1 if bad else 0


def cmd_add(args):
    pos = [a for a in args if not a.startswith("--") and a not in (opt(args, "--from"), opt(args, "--source"), opt(args, "--version"), opt(args, "--when"))]
    name = pos[0] if pos else None
    if not name or not name.replace("-", "").isalnum():
        print('usage: skills add <name> --when "<when to use it>" --source "<url or origin>" --version "<v>" [--from <folder with SKILL.md>] [--refresh]', file=sys.stderr)
        return 2
    d = os.path.join(BASE, name)
    src = opt(args, "--from")
    if src:
        if not os.path.isfile(os.path.join(src, "SKILL.md")):
            print("--from must be a folder that contains SKILL.md", file=sys.stderr)
            return 2
        if os.path.exists(d) and "--refresh" not in args:
            print(f"{name} already exists; use --refresh to replace it", file=sys.stderr)
            return 1
        shutil.copytree(src, d, dirs_exist_ok=True)
    if not os.path.isfile(os.path.join(d, "SKILL.md")):
        print(f"skills/external/{name}/SKILL.md does not exist: write it or use --from", file=sys.stderr)
        return 1
    reg = registry()
    entry = next((s for s in reg["skills"] if s["name"] == name), None)
    if entry is None:
        when, source = opt(args, "--when"), opt(args, "--source")
        if not when or not source:
            print("a new skill needs --when and --source", file=sys.stderr)
            return 2
        entry = {"name": name, "when": when, "source": source, "enabled": True}
        reg["skills"].append(entry)
    for key in ("version", "when", "source"):
        if opt(args, "--" + key):
            entry[key] = opt(args, "--" + key)
    entry["hash"], entry["registered"] = folder_hash(d), now()
    save_json(REG, reg)
    print(f"registered {name} hash={entry['hash']}")
    return 0


def cmd_show(args):
    name = args[0] if args else ""
    f = os.path.join(BASE, name, "SKILL.md")
    if not os.path.isfile(f):
        print(f"unknown external skill: {name}", file=sys.stderr)
        return 1
    print(read(f))
    return 0


def command(root, args):
    cmds = {"list": cmd_list, "check": cmd_check, "add": cmd_add, "show": cmd_show}
    if not args or args[0] not in cmds:
        print("skills <list|show <name>|add <name> ...|check>   (external skills live in skills/external/)", file=sys.stderr)
        return 2
    return cmds[args[0]](args[1:])
