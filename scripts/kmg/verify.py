# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Read the code and prove it follows the project's rules. Static checks always; toolchain checks with --full.
Exit: 0 pass, 1 errors found, 3 blocked (a required tool/rules file is missing). BLOCKED never counts as pass."""
import fnmatch, json, os, re, sys
from . import SKILL_VERSION
from .detect import detect
from .rules import build_rules
from .util import (iter_files, kmg_dir, load_json, now, read, rel, run, save_json, tree_fingerprint, ensure_kmg)


def F(check, severity, where, message):
    return {"check": check, "severity": severity, "where": where, "message": message}


def _pkg_match(pkg, patterns):
    return any(fnmatch.fnmatch(pkg, p) for p in patterns)


def check_layers(det, rules):
    out = []
    by_name = {p["name"]: p for p in det["projects"]}
    cm = rules.get("cross_module", {})
    for p in det["projects"]:
        if p["is_test"]:
            continue
        lr = rules["layers"].get(p["layer"])
        if lr:
            for r in p["refs"]:
                t = by_name.get(r)
                if t and t["layer"] not in lr["may_reference_layers"] and not t["is_test"] and t["layer"] != "other":
                    out.append(F("layers", "error", p["path"], f"{p['layer']} must not reference {t['layer']} ({r})"))
                if t and t["is_test"]:
                    out.append(F("layers", "error", p["path"], f"production project references test project {r}"))
            for pk in p["packages"]:
                if _pkg_match(pk, lr["forbidden_packages"]):
                    out.append(F("layers", "error", p["path"], f"{p['layer']} must not use package {pk}"))
        if cm.get("enabled") and p["module"]:
            for r in p["refs"]:
                t = by_name.get(r)
                if t and t["module"] and t["module"] != p["module"] and t["layer"] not in cm["allowed_target_layers"]:
                    out.append(F("cross-module", "error", p["path"], f"module {p['module']} references {r} (module {t['module']}, layer {t['layer']}); only {cm['allowed_target_layers']} allowed"))
    return out


def _allowed(path, allow):
    return any(re.search(a, "/" + path) for a in allow)


def check_code_rules(root, rules):
    out = []
    compiled = [(r, re.compile(r["pattern"])) for r in rules["code_rules"]]
    lim = rules["limits"]
    for f in iter_files(root, (".cs",)):
        r_ = rel(root, f)
        if "/Migrations/" in "/" + r_ or r_.endswith((".Designer.cs", ".g.cs")):
            continue
        lines = read(f).splitlines()
        if len(lines) > lim["max_file_lines"]:
            out.append(F("file-size", "warn", r_, f"{len(lines)} lines (> {lim['max_file_lines']}): split review required"))
        for rule, rx in compiled:
            if rule.get("only") and not re.search(rule["only"], "/" + r_):
                continue
            if _allowed(r_, rule["allow"]):
                continue
            for i, line in enumerate(lines, 1):
                s = line.strip()
                if s.startswith(("//", "///", "*")):
                    continue
                if rx.search(line):
                    out.append(F(rule["id"], rule["severity"], f"{r_}:{i}", rule["why"]))
                    break  # one finding per file per rule keeps the report readable
    return out


def tracked_files(root):
    code, out = run(["git", "ls-files"], cwd=root)
    if code == 0 and out.strip():
        return [os.path.join(root, x) for x in out.splitlines() if x.strip()]
    return list(iter_files(root))


def check_secrets(root, rules):
    out = []
    pats = [(s["id"], re.compile(s["pattern"])) for s in rules["secret_patterns"]]
    allow = rules["secret_allow"]
    for f in tracked_files(root):
        r_ = rel(root, f)
        base = os.path.basename(f)
        if re.search(r"(^|\.)(pem|pfx|p12|key)$", base) or base in (".env",) or base.endswith(".env"):
            out.append(F("secrets", "error", r_, "sensitive file is tracked by git"))
            continue
        if not f.lower().endswith((".cs", ".json", ".yml", ".yaml", ".config", ".props", ".ps1", ".sh", ".txt", ".ts", ".js", ".dart", ".xml")):
            continue
        if _allowed(r_, allow) or "/kmg-agent-skill/" in "/" + r_:
            continue
        text = read(f)
        for sid, rx in pats:
            m = rx.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                out.append(F("secrets", "error", f"{r_}:{line}", f"possible {sid}"))
                break
    return out


def check_migrations(det):
    out = []
    if det["dbcontexts"] and not det["migrations"]:
        out.append(F("migrations", "warn", ", ".join(det["dbcontexts"][:3]), "DbContext(s) exist but no migration/model snapshot found: schema is not versioned yet"))
    return out


def check_config(root, rules):
    out = []
    for f in iter_files(root, (".json",)):
        r_ = rel(root, f)
        if not os.path.basename(f).startswith("appsettings") or "Development" in r_ or "Test" in r_:
            continue
        if re.search(r'"SigningKeys"\s*:\s*\[\s*\{[^}]*"PrivateKey"\s*:\s*"[^"]{20,}"', read(f), re.S):
            out.append(F("config", "error", r_, "signing private key committed in non-development config"))
    return out


def toolchain(root, det, rules, full):
    out, ran = [], {}
    if not full:
        return out, {"requested": False}
    sol = det["solution"]
    if "dotnet" not in det["stacks"] or not sol:
        return out, {"requested": True, "note": "no dotnet solution"}
    tc = rules["toolchain"]

    def step(name, cmd, ok=lambda c, o: c == 0, tail=12):
        code, text = run(cmd, cwd=root)
        if code == 127:
            out.append(F(name, "blocked", " ".join(cmd[:2]), f"{cmd[0]} not found: cannot verify (BLOCKED, not a pass)"))
            ran[name] = "BLOCKED"
            return False
        good = ok(code, text)
        ran[name] = "PASS" if good else "FAIL"
        if not good:
            out.append(F(name, "error", " ".join(cmd[:3]), "\n".join(text.strip().splitlines()[-tail:])))
        return good

    built = True
    if tc["build"]:
        built = step("build", ["dotnet", "build", sol, "--nologo", "-v", "q"] + (["-warnaserror"] if rules["warnings_are_errors"] else []))
    if tc["test"] and built:
        step("test", ["dotnet", "test", sol, "--no-build", "--nologo", "-v", "q"], tail=25)
    elif tc["test"]:
        ran["test"] = "SKIPPED (build failed)"
    if tc["format"]:
        step("format", ["dotnet", "format", sol, "--verify-no-changes", "--no-restore"])
    if tc["vulnerable_packages"]:
        step("vulnerable-packages", ["dotnet", "list", sol, "package", "--vulnerable", "--include-transitive"],
             ok=lambda c, o: c == 0 and "has the following vulnerable packages" not in o)
    return out, {"requested": True, "steps": ran}


def run_verify(root, full=False, quiet=False, attest=None, slop_base=None):
    ensure_kmg(root)
    rules_path = os.path.join(kmg_dir(root), "rules.json")
    rules = load_json(rules_path)
    findings = []
    if rules is None:
        rules = build_rules({})
        findings.append(F("onboarding", "blocked", ".kmg/rules.json", "project not onboarded: running with default rules (run `kmg.py onboard`)"))
    det = detect(root)
    from .slop import scan as slop_scan
    # Anti-slop runs first and without the toolchain: it judges what this change wrote (lines added since the
    # request start, else since HEAD), so it holds even when tests are skipped for speed.
    slop = slop_scan(root, base=slop_base)
    findings += slop
    findings += check_layers(det, rules) + check_code_rules(root, rules) + check_secrets(root, rules) + check_migrations(det) + check_config(root, rules)
    static_errors = sum(1 for f in findings if f["severity"] == "error")
    if full and static_errors:
        # Fail fast: a static or slop error already fails the run; build and tests would only cost time.
        tcf, tcinfo = [], {"requested": True, "steps": {k: "SKIPPED (static/slop errors first)" for k in ("build", "test")}}
    else:
        tcf, tcinfo = toolchain(root, det, rules, full)
    findings += tcf
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("error", "warn", "blocked")}
    status = "FAIL" if counts["error"] else ("BLOCKED" if counts["blocked"] else "PASS")
    # Toolchain unavailable here but run elsewhere (e.g. the IDE on the developer machine): an explicit,
    # recorded attestation turns BLOCKED into ATTESTED. ATTESTED is never PASS: certify reports it as residue.
    tc_blocked = [f for f in findings if f["severity"] == "blocked" and f["check"] in ("build", "test", "format", "vulnerable-packages")]
    if status == "BLOCKED" and attest and len(tc_blocked) == counts["blocked"] and len(attest.strip()) >= 15:
        status = "ATTESTED"
        tcinfo["attestation"] = attest.strip()
        for f in tc_blocked:
            f["severity"] = "attested"
        counts["blocked"] = 0
    result = {"at": now(), "skill_version": SKILL_VERSION, "full": full, "fingerprint": tree_fingerprint(root), "status": status,
              "slop": {"base": slop_base or "HEAD", "errors": sum(1 for f in slop if f["severity"] == "error"), "warnings": sum(1 for f in slop if f["severity"] == "warn")},
              "counts": counts, "toolchain": tcinfo, "projects": len(det["projects"]), "findings": findings}
    save_json(os.path.join(kmg_dir(root), "temp", "verify-full.json" if full else "verify.json"), result)
    if full or True:
        save_json(os.path.join(kmg_dir(root), "temp", "verify-last.json"), result)
    if not quiet:
        print(f"KMG VERIFY {status}  errors={counts['error']} warnings={counts['warn']} blocked={counts['blocked']}  full={full}  tree={result['fingerprint']}")
        print(f"  anti-slop (lines added since {result['slop']['base']}): errors={result['slop']['errors']} warnings={result['slop']['warnings']}")
        if tcinfo.get("steps"):
            print("  toolchain: " + ", ".join(f"{k}={v}" for k, v in tcinfo["steps"].items()))
        elif not full:
            print("  toolchain: not run (add --full for build/test/format/vulnerability scan)")
        if tcinfo.get("attestation"):
            print(f"  toolchain ATTESTED (not machine-verified here): {tcinfo['attestation']}")
        order = {"error": 0, "blocked": 1, "warn": 2, "attested": 3}
        for f in sorted(findings, key=lambda x: order[x["severity"]])[:60]:
            msg = f["message"].replace("\n", "\n      ")
            print(f"  [{f['severity'].upper():7}] {f['check']:20} {f['where']}  {msg}")
        if len(findings) > 60:
            print(f"  ... {len(findings) - 60} more in .kmg/temp/verify*.json")
    return result


def command(root, args):
    attest = args[args.index("--attest") + 1] if "--attest" in args and args.index("--attest") + 1 < len(args) else None
    base = args[args.index("--base") + 1] if "--base" in args and args.index("--base") + 1 < len(args) else None
    r = run_verify(root, full="--full" in args, attest=attest, slop_base=base)
    return {"PASS": 0, "ATTESTED": 0, "FAIL": 1, "BLOCKED": 3}[r["status"]]
