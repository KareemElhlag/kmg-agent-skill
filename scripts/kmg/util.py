# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Shared helpers: repo root, subprocess, hashing, json, console output."""
import hashlib, json, os, re, shutil, subprocess, sys, datetime

SKIP_DIRS = {"bin", "obj", "node_modules", ".git", ".vs", ".idea", ".kmg", "TestResults", "temp", "artifacts", ".dart_tool"}
OUTPUT_DIRS = {"dist", "build"}  # build output, except inside documentation folders (docs/build is documentation)


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def find_root(start=None):
    """Repository root = nearest ancestor containing .git (works from any sub-folder); else start."""
    cur = os.path.abspath(start or os.getcwd())
    probe = cur
    while True:
        if os.path.exists(os.path.join(probe, ".git")):
            return probe
        parent = os.path.dirname(probe)
        if parent == probe:
            return cur
        probe = parent


def kmg_dir(root):
    return os.path.join(root, ".kmg")


def ensure_kmg(root):
    d = kmg_dir(root)
    os.makedirs(os.path.join(d, "temp"), exist_ok=True)
    os.makedirs(os.path.join(d, "requests"), exist_ok=True)
    gi = os.path.join(d, ".gitignore")
    if not os.path.exists(gi):
        write(gi, "temp/\nlocal.json\n")
    return d


def read(path, default=""):
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            return f.read()
    except OSError:
        return default


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def load_json(path, default=None):
    try:
        return json.loads(read(path))
    except (ValueError, OSError):
        return default


def save_json(path, obj):
    write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def run(cmd, cwd=None, timeout=900):
    """Run a command, return (exit_code, combined_output). exit 127 when the tool is missing."""
    if shutil.which(cmd[0]) is None:
        return 127, f"{cmd[0]}: not found"
    if cmd[0] == "git":
        # Non-ASCII paths (e.g. Arabic) must come back as real names, not quoted octal escapes.
        cmd = ["git", "-c", "core.quotepath=false"] + list(cmd[1:])
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, f"timeout after {timeout}s: {' '.join(cmd)}"


def iter_files(root, exts=None, skip=SKIP_DIRS):
    for dp, dns, fns in os.walk(root):
        in_docs = "docs" in os.path.relpath(dp, root).replace("\\", "/").lower().split("/")
        dns[:] = [d for d in dns if d not in skip and not (d in OUTPUT_DIRS and not in_docs)]
        for fn in fns:
            if exts is None or fn.lower().endswith(exts):
                yield os.path.join(dp, fn)


def rel(root, path):
    return os.path.relpath(path, root).replace("\\", "/")


def tree_fingerprint(root, exclude=None):
    """Hash of HEAD + tracked diffs + untracked file contents. `exclude` = globs ignored (e.g. documentation paths), .kmg/ always ignored."""
    import fnmatch
    exclude = list(exclude or [])

    def skipped(name):
        return name.startswith(".kmg/") or any(fnmatch.fnmatch(name, g) or fnmatch.fnmatch("/" + name, "*" + g.lstrip("*")) for g in exclude)

    h = hashlib.sha1()
    pathspec = [".", ":(exclude).kmg"] + [f":(exclude,glob){g}" for g in exclude]
    code, out = run(["git", "rev-parse", "HEAD"], cwd=root)
    h.update(out.encode())
    code, out = run(["git", "diff", "HEAD", "--"] + pathspec, cwd=root)
    h.update(out.encode("utf-8", "replace"))
    code, out = run(["git", "ls-files", "--others", "--exclude-standard"], cwd=root)
    for name in sorted(x.strip() for x in out.split("\n")):
        if name and not skipped(name):
            h.update(name.encode())
            try:
                with open(os.path.join(root, name), "rb") as f:
                    h.update(f.read())
            except OSError:
                pass
    return h.hexdigest()[:16]


def changed_files(root):
    code, out = run(["git", "status", "--porcelain"], cwd=root)
    files = []
    for line in out.splitlines():
        if len(line) > 3:
            p = line[3:].strip().strip('"')
            if " -> " in p:
                p = p.split(" -> ")[-1]
            if not p.startswith(".kmg/"):
                files.append(p)
    return files


class Out:
    @staticmethod
    def h(t):
        print(f"\n=== {t} ===")

    @staticmethod
    def line(t=""):
        print(t)


def slug(text, n=40):
    # ASCII only: request folders must be safe on every OS and in every tool (Arabic requests get a numbered id).
    s = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    return (s[:n] or "request").strip("-")


def changed_since(root, head):
    """Files changed relative to `head` (committed + staged + unstaged) plus untracked files; .kmg/ excluded."""
    files = set()
    if head:
        code, out = run(["git", "diff", "--name-only", head], cwd=root)
        files.update(x.strip() for x in out.splitlines() if code == 0 and x.strip())
    code, out = run(["git", "ls-files", "--others", "--exclude-standard"], cwd=root)
    files.update(x.strip() for x in out.splitlines() if code == 0 and x.strip())
    if not head:
        files.update(changed_files(root))
    return sorted(f for f in files if not f.startswith(".kmg/"))


def git_head(root):
    code, out = run(["git", "rev-parse", "HEAD"], cwd=root)
    return out.strip() if code == 0 else None


def existed_at(root, head, path):
    code, _ = run(["git", "cat-file", "-e", f"{head}:{path}"], cwd=root)
    return code == 0
