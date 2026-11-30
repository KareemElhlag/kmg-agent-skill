# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Read a repository and describe it: stacks, projects, layers, modules, docs, CI, DbContexts."""
import os, re
from .util import iter_files, read, rel, run

LAYER_WORDS = [("SharedKernel", "kernel"), ("Contracts", "contracts"), ("Domain", "domain"), ("Application", "application"),
               ("Infrastructure", "infrastructure"), ("Api", "api"), ("Host", "host"), ("Hosting", "host"), ("Web", "api")]


def infer_layer(name, is_test, path=""):
    if is_test:
        return "tests"
    if "/Hosting/" in "/" + path.replace("\\", "/") and name.endswith(".Api"):
        return "host"
    parts = name.split(".")
    for word, layer in LAYER_WORDS:
        if word in parts:
            return layer
    return "other"


def module_of(path):
    segs = path.replace("\\", "/").split("/")
    for i, s in enumerate(segs):
        if s.lower() == "modules" and i + 1 < len(segs):
            return segs[i + 1]
    return None


def parse_csproj(root, path):
    text = read(path)
    name = os.path.splitext(os.path.basename(path))[0]
    refs = [os.path.splitext(os.path.basename(r.replace("\\", "/")))[0] for r in re.findall(r'<ProjectReference\s+Include="([^"]+)"', text)]
    pkgs = re.findall(r'<PackageReference\s+Include="([^"]+)"', text)
    is_test = name.endswith("Tests") or "Microsoft.NET.Test.Sdk" in pkgs or "xunit.v3" in pkgs or "IsTestProject>true" in text
    p = rel(root, path)
    return {"name": name, "path": p, "refs": refs, "packages": pkgs, "is_test": is_test,
            "layer": infer_layer(name, is_test, p), "module": module_of(p),
            "tfm": (re.findall(r"<TargetFramework>([^<]+)<", text) or [""])[0]}


def detect(root):
    d = {"root": root, "stacks": [], "projects": [], "docs": [], "ci": [], "flags": {}, "dbcontexts": [], "migrations": []}
    files = list(iter_files(root))
    names = {os.path.basename(f) for f in files}
    low = {f.lower() for f in names}
    if any(f.endswith((".csproj", ".sln", ".slnx")) for f in low):
        d["stacks"].append("dotnet")
    if "package.json" in names:
        d["stacks"].append("node")
    if "pubspec.yaml" in names:
        d["stacks"].append("flutter")
    if "pyproject.toml" in names or "requirements.txt" in names:
        d["stacks"].append("python")
    if "go.mod" in names:
        d["stacks"].append("go")
    for f in files:
        if f.endswith(".csproj"):
            d["projects"].append(parse_csproj(root, f))
    d["projects"].sort(key=lambda p: p["path"])
    sol = [rel(root, f) for f in files if f.endswith((".sln", ".slnx"))]
    d["solution"] = sol[0] if sol else None
    # docs: architecture / ADR / workflow-ish documents
    for f in files:
        r = rel(root, f)
        if r.lower().endswith(".md") and re.search(r"(architecture|adr|design|workflow|contributing|conventions|testing|build)", r, re.I) and not r.startswith(("docs/kmg-agent-skill", ".kmg")):
            d["docs"].append(r)
    d["docs"].sort()
    d["changelog"] = next((rel(root, f) for f in files if os.path.basename(f).lower() in ("build-log.md", "changelog.md", "changes.md", "history.md")), None)
    for c in (".github/workflows", "azure-pipelines.yml", ".gitlab-ci.yml", "Jenkinsfile"):
        if os.path.exists(os.path.join(root, c)):
            d["ci"].append(c)
    d["flags"] = {
        "docker_compose": any(n.startswith("docker-compose") for n in low),
        "editorconfig": ".editorconfig" in low,
        "global_json": "global.json" in low,
        "central_packages": "directory.packages.props" in low,
        "treat_warnings_as_errors": "TreatWarningsAsErrors>true" in read(os.path.join(root, "Directory.Build.props")),
        "copilot_instructions": os.path.exists(os.path.join(root, ".github", "copilot-instructions.md")),
        "has_tests": any(p["is_test"] for p in d["projects"]),
    }
    for f in files:
        if f.endswith(".cs") and "/Migrations/" not in f.replace("\\", "/"):
            if re.search(r"class\s+\w+\s*(<[^>]*>)?\s*(\([^)]*\))?\s*:\s*(\w+\.)?(\w*DbContext)\b", read(f)):
                d["dbcontexts"].append(rel(root, f))
        if f.endswith("ModelSnapshot.cs"):
            d["migrations"].append(rel(root, f))
    modules = sorted({p["module"] for p in d["projects"] if p["module"]})
    d["modules"] = modules
    layers = {p["layer"] for p in d["projects"] if not p["is_test"]}
    if modules:
        d["style_guess"] = "modular-monolith"
    elif {"domain", "application", "infrastructure"} <= layers:
        d["style_guess"] = "clean-layers"
    else:
        d["style_guess"] = "unknown"
    code, out = run(["git", "log", "--oneline", "-1"], cwd=root)
    d["git_head"] = out.strip() if code == 0 else None
    code, out = run(["git", "remote", "get-url", "origin"], cwd=root)
    d["git_remote"] = out.strip() if code == 0 else None
    return d
