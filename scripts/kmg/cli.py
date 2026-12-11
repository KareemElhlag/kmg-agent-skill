# Created By: Karim-(KaReem Elhlag)-Abdelhady
import os, sys
from . import SKILL_VERSION
from .util import find_root, kmg_dir

HELP = f"""kmg {SKILL_VERSION}
  onboard [--questions | --answers file.json | --defaults | --force]   first run on a project: detect, ask, place, derive rules
  verify  [--full] [--base <ref>]                                        anti-slop first, then layers, rules, secrets, migrations (+build/test/format/vuln with --full)
  slop    [--base <ref>] [--all] [--commit-msg <file>]                   anti-slop only: lines added since base (default HEAD); fast, no toolchain
  request new "<text>" | advance <id> <R1..R9> [opts] | status [id] | list | reopen <id> --to R5
  harness init|add|approve|amend|status|next [--start]|smoke|pass|fail|block|handoff|check   feature list, evidence, handoff (HARNESS.md)
  skills list|show <name>|add <name> ...|check                           external skills in skills/external/ (EXTERNAL_SKILLS.md)
  certify [--request <id>]                                               Senior Monitor, bound to the current tree
  status                                                                 onboarding + latest request
  --root <path> overrides repository root detection."""


def main(argv):
    root = None
    if "--root" in argv:
        i = argv.index("--root")
        root = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    root = find_root(root)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(HELP)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "onboard":
        from .onboard import command
    elif cmd == "verify":
        from .verify import command
    elif cmd == "slop":
        from .slop import command
    elif cmd == "request":
        from .requests import command
    elif cmd == "harness":
        from .harness import command
    elif cmd == "skills":
        from .skills import command
    elif cmd == "certify":
        from .certify import command
    elif cmd == "status":
        def command(r, a):
            ok = os.path.exists(os.path.join(kmg_dir(r), "profile.json"))
            print(f"root: {r}\nonboarded: {ok}")
            from .requests import cmd_list
            return cmd_list(r, a)
    else:
        print(HELP, file=sys.stderr)
        return 2
    return command(root, rest)
