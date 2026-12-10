# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Anti-slop check (ANTI_SLOP.md). Runs while code is being written and before build/tests: static, fast, no toolchain.
Judges only ADDED lines (diff against a base: the request start, else HEAD) plus untracked files, so it gates what this
change writes, not the legacy. `--all` audits every tracked file (report).
  kmg.py slop [--base <ref>] [--all] [--commit-msg <file>]      exit 0 pass, 1 errors"""
import fnmatch, os, re, sys
from .slop_rules import default_slop_config
from .util import kmg_dir, load_json, now, read, run, save_json, tree_fingerprint

ALLOW_MARK = re.compile(r"kmg:allow-slop\s+([\w-]+)\s+\S.{3,}")
BINARY = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg", ".pdf", ".zip", ".dll", ".exe", ".woff", ".woff2", ".ttf", ".lock", ".min.js", ".map")


def config(root):
    rules = load_json(os.path.join(kmg_dir(root), "rules.json"), {}) or {}
    cfg = rules.get("slop")
    if not cfg:  # onboarded before 2.6.0: defaults apply until `onboard --force`
        prof = (load_json(os.path.join(kmg_dir(root), "profile.json"), {}) or {}).get("answers", {})
        cfg = default_slop_config(prof)
    return cfg


def F(check, severity, where, message):
    return {"check": check, "severity": severity, "where": where, "message": message}


def _ext_ok(path, exts):
    return exts == "*" or path.lower().endswith(tuple(exts))


def _re_any(path, patterns):
    return any(re.search(p, "/" + path) for p in patterns or [])


def added_lines(root, base):
    """{path: [(line_no, text)]} for lines added since `base` (committed, staged, unstaged) and every line of untracked files."""
    out = {}
    code, diff = run(["git", "diff", "-U0", "--no-color", "--no-ext-diff", base or "HEAD", "--", ".", ":(exclude).kmg"], cwd=root)
    if code == 0:
        cur, ln = None, 0
        for line in diff.splitlines():
            if line.startswith("+++ "):
                p = line[4:].strip()
                cur = None if p == "/dev/null" else (p[2:] if p.startswith("b/") else p)
            elif line.startswith("@@"):
                m = re.search(r"\+(\d+)", line)
                ln = int(m.group(1)) if m else 0
            elif cur and line.startswith("+") and not line.startswith("+++"):
                out.setdefault(cur, []).append((ln, line[1:]))
                ln += 1
    code, untracked = run(["git", "ls-files", "--others", "--exclude-standard"], cwd=root)
    for p in (x.strip() for x in untracked.splitlines() if code == 0):
        if p and not p.startswith(".kmg/"):
            out[p] = list(enumerate(read(os.path.join(root, p)).splitlines(), 1))
    return out


def all_lines(root):
    code, files = run(["git", "ls-files"], cwd=root)
    out = {}
    for p in (x.strip() for x in files.splitlines() if code == 0):
        if p and not p.startswith(".kmg/") and not p.lower().endswith(BINARY):
            out[p] = list(enumerate(read(os.path.join(root, p)).splitlines(), 1))
    return out


def _phrase_regex(cfg):
    words = []
    for lang, items in (cfg.get("phrases") or {}).items():
        for w in items:
            w = w.strip()
            if not w:
                continue
            esc = re.escape(w)
            words.append(rf"(?<![\w]){esc}(?![\w])" if lang == "en" else esc)
    return re.compile("|".join(words), re.I) if words else None


def judge_lines(path, lines, cfg, compiled, phrases):
    """Findings for one file. One finding per rule per file keeps the report readable; the count is in the message."""
    found = {}
    if path.lower().endswith(BINARY) or _re_any(path, cfg.get("self_allow")):
        return []
    phrase_file = _ext_ok(path, cfg.get("phrase_exts", [])) or _re_any(path, cfg.get("phrase_paths"))
    for ln, text in lines:
        allow = ALLOW_MARK.search(text)
        skip_ids = {allow.group(1)} if allow else set()
        for rule, rx, unless in compiled:
            if rule["id"] in skip_ids or not _ext_ok(path, rule["exts"]):
                continue
            if rule.get("only") and not re.search(rule["only"], "/" + path):
                continue
            if _re_any(path, rule.get("allow")):
                continue
            if rx.search(text) and not (unless and unless.search(text)):
                hit = found.setdefault(rule["id"], [rule, ln, 0, text.strip()])
                hit[2] += 1
        if phrases and phrase_file and "slop-phrase" not in skip_ids:
            m = phrases.search(text)
            if m:
                hit = found.setdefault("slop-phrase", [{"id": "slop-phrase", "severity": cfg.get("phrase_severity", "error"),
                                                        "why": "filler/marketing phrase: say the concrete thing or delete it"}, ln, 0, m.group(0)])
                hit[2] += 1
    out = []
    for rid, (rule, ln, n, sample) in found.items():
        more = f" (+{n - 1} more in this file)" if n > 1 else ""
        out.append(F(rid, rule["severity"], f"{path}:{ln}", f"{rule['why']}{more} | {sample[:90]}"))
    return out


def compile_rules(cfg):
    out = []
    for r in cfg.get("rules", []):
        try:
            out.append((r, re.compile(r["pattern"]), re.compile(r["unless"]) if r.get("unless") else None))
        except re.error as e:
            print(f"slop rule {r.get('id')} has an invalid pattern: {e}", file=sys.stderr)
    return out


def scan(root, base=None, all_files=False):
    cfg = config(root)
    if not cfg.get("enabled", True):
        return []
    compiled, phrases = compile_rules(cfg), _phrase_regex(cfg)
    files = all_lines(root) if all_files else added_lines(root, base)
    findings = []
    for path in sorted(files):
        findings += judge_lines(path, files[path], cfg, compiled, phrases)
    return findings


def judge_text(root, text, where):
    """Filler phrases and generator leftovers in free text: closing reports, records, review notes."""
    cfg = config(root)
    compiled = [(dict(r, exts="*", allow=[], only=None), rx, u) for r, rx, u in compile_rules(cfg) if r["id"] in ("slop-ai-artifact", "slop-unproven-claim")]
    lines = list(enumerate(text.splitlines(), 1))
    return judge_lines(where + ".md", lines, dict(cfg, phrase_exts=[".md"], self_allow=[]), compiled, _phrase_regex(cfg))


def judge_commit_message(root, msg):
    cfg = config(root)
    lines = [l for l in msg.splitlines() if l.strip() and not l.startswith("#")]
    if not lines:
        return [F("slop-commit", "error", "commit message", "empty commit message")]
    subject = lines[0].strip()
    bare = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", subject)
    out = []
    if re.match(cfg.get("generic_commit", r"$^"), bare):
        out.append(F("slop-commit", "error", "subject", f"says nothing about what changed or why: {subject!r}"))
    elif len(bare) < cfg.get("min_commit_subject", 12) and not subject.lower().startswith(("merge", "revert")):
        out.append(F("slop-commit", "error", "subject", f"too short to say what changed ({len(bare)} chars): {subject!r}"))
    out += judge_text(root, "\n".join(lines), "commit message")
    return out


def report(findings, label):
    errors = sum(1 for f in findings if f["severity"] == "error")
    warns = sum(1 for f in findings if f["severity"] == "warn")
    print(f"KMG SLOP {'FAIL' if errors else 'PASS'}  errors={errors} warnings={warns}  ({label})")
    for f in sorted(findings, key=lambda x: x["severity"] != "error")[:60]:
        print(f"  [{f['severity'].upper():5}] {f['check']:24} {f['where']}  {f['message']}")
    if len(findings) > 60:
        print(f"  ... {len(findings) - 60} more in .kmg/temp/slop.json")
    return errors


def command(root, args):
    def opt(name):
        return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None
    if "--commit-msg" in args:
        findings = judge_commit_message(root, read(opt("--commit-msg")))
        return 1 if report(findings, "commit message") else 0
    base = opt("--base")
    findings = scan(root, base=base, all_files="--all" in args)
    label = "all tracked files" if "--all" in args else f"lines added since {base or 'HEAD'} + untracked"
    os.makedirs(os.path.join(kmg_dir(root), "temp"), exist_ok=True)
    save_json(os.path.join(kmg_dir(root), "temp", "slop.json"), {"at": now(), "scope": label, "fingerprint": tree_fingerprint(root), "findings": findings})
    return 1 if report(findings, label) else 0
