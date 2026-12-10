# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Default rule sets, tuned by onboarding answers and stored in .kmg/rules.json (editable by the team)."""

DEFAULT_LAYER_RULES = {
    "domain":         {"may_reference_layers": ["kernel", "domain", "contracts"],
                       "forbidden_packages": ["Microsoft.EntityFrameworkCore*", "Microsoft.AspNetCore*", "Npgsql*", "Dapper*", "StackExchange.Redis*"]},
    "application":    {"may_reference_layers": ["kernel", "domain", "application", "contracts"],
                       "forbidden_packages": ["Microsoft.EntityFrameworkCore*", "Npgsql*", "Microsoft.AspNetCore.Mvc*"]},
    "infrastructure": {"may_reference_layers": ["kernel", "domain", "application", "infrastructure", "contracts"], "forbidden_packages": []},
    "api":            {"may_reference_layers": ["kernel", "application", "api", "contracts", "domain", "infrastructure", "other"], "forbidden_packages": ["Microsoft.EntityFrameworkCore*", "Npgsql*"]},
    "contracts":      {"may_reference_layers": ["kernel", "contracts"], "forbidden_packages": ["Microsoft.EntityFrameworkCore*", "Microsoft.AspNetCore*"]},
    "kernel":         {"may_reference_layers": ["kernel"], "forbidden_packages": []},
    "host":           {"may_reference_layers": ["kernel", "domain", "application", "infrastructure", "api", "contracts", "host", "other"], "forbidden_packages": []},
    "other":          {"may_reference_layers": ["kernel", "domain", "application", "infrastructure", "api", "contracts", "host", "other"], "forbidden_packages": []},
}

# severity: error fails verify, warn is tracked residue. allow = regex of paths where the pattern is legitimate.
DEFAULT_CODE_RULES = [
    {"id": "no-async-void", "pattern": r"\basync\s+void\b", "severity": "error", "exts": [".cs"], "allow": [], "why": "async void swallows exceptions and cannot be awaited"},
    {"id": "no-blocking-async", "pattern": r"(?<![Cc]ontext)(?<!\bResult)\.Result\b(?!\s*=[^=])|\.Wait\(\)|GetAwaiter\(\)\.GetResult\(\)", "severity": "error", "exts": [".cs"], "allow": [r"/Program\.cs$"], "why": "blocking on async risks deadlocks and thread starvation"},
    {"id": "no-direct-clock", "pattern": r"DateTime(Offset)?\.(Now|UtcNow|Today)\b", "severity": "error", "exts": [".cs"], "allow": [r"Tests?/"], "why": "time comes only from IClock (SharedKernel.Abstractions)"},
    {"id": "no-timeprovider-outside-clock", "pattern": r"\bTimeProvider\b", "severity": "error", "exts": [".cs"], "allow": [r"SystemClock\.cs$", r"SharedKernelInfrastructureExtensions\.cs$", r"PlatformServiceExtensions\.cs$", r"Tests?/"], "why": "inject IClock, not TimeProvider: IClock is the only allowed source of time"},
    {"id": "no-environment-tickcount", "pattern": r"Environment\.TickCount|DateTime\.UnixEpoch\.AddSeconds", "severity": "warn", "exts": [".cs"], "allow": [r"Tests?/"], "why": "derive time from IClock"},
    {"id": "no-console", "pattern": r"\bConsole\.(Write|WriteLine)\(", "severity": "error", "exts": [".cs"], "allow": [r"/tests?/", r"Tests?/"], "why": "use structured logging"},
    {"id": "no-thread-sleep", "pattern": r"\bThread\.Sleep\(", "severity": "error", "exts": [".cs"], "allow": [r"Tests?/"], "why": "use Task.Delay with a cancellation token"},
    {"id": "no-empty-catch", "pattern": r"catch\s*(\([^)]*\))?\s*\{\s*\}", "severity": "error", "exts": [".cs"], "allow": [], "why": "swallowed exceptions hide failures"},
    {"id": "no-new-httpclient", "pattern": r"new\s+HttpClient\(", "severity": "error", "exts": [".cs"], "allow": [r"Tests?/"], "why": "use IHttpClientFactory (timeouts, pooling)"},
    {"id": "no-pragma-disable", "pattern": r"#pragma\s+warning\s+disable(?!.*(//|/\*))", "severity": "warn", "exts": [".cs"], "allow": [], "why": "suppressions need a justification comment"},
    {"id": "no-todo", "pattern": r"\b(TODO|FIXME|HACK)\b", "severity": "warn", "exts": [".cs", ".ts", ".dart"], "allow": [], "why": "unowned markers become silent debt"},
    {"id": "controller-no-dbcontext", "pattern": r"\b\w*DbContext\b", "severity": "error", "exts": [".cs"], "only": r"Controllers?/", "allow": [], "why": "controllers stay thin: no direct persistence access"},
    {"id": "no-select-star-sql", "pattern": r"(?i)select\s+\*\s+from", "severity": "warn", "exts": [".cs"], "allow": [r"Tests?/"], "why": "explicit columns only"},
]

SECRET_PATTERNS = [
    ("aws-access-key", r"AKIA[0-9A-Z]{16}"),
    ("private-key", r"-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----"),
    ("github-token", r"gh[pousr]_[A-Za-z0-9]{30,}"),
    ("slack-token", r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    ("connection-string-password", r"(?i)(;|\")\s*(password|pwd)\s*=\s*(?!<|\{|\$|\s*;)[^;\"'\s]{4,}"),
    ("json-secret-value", r"(?i)\"(password|secret|apikey|api_key|token|privatekey|pepper)\"\s*:\s*\"(?!\s*\"|<|\{|\$|CHANGE|REPLACE|dev-)[^\"]{8,}\""),
]
# Files/paths where a secret-looking value is a documented dev placeholder, not a leak.
SECRET_ALLOW = [r"DbContextFactory\.cs$", r"\.example$", r"docs/", r"Tests?/", r"appsettings\.Development\.json$", r"docker-compose"]

LIMITS = {"max_file_lines": 500, "warn_file_lines": 400}

from .slop_rules import default_slop_config  # noqa: E402  (anti-slop rules live in their own module)


def build_rules(profile_answers, det=None):
    strict = profile_answers.get("strictness", "strict") == "strict"
    rules = {
        "version": 1,
        "strict": strict,
        "layers": DEFAULT_LAYER_RULES,
        "cross_module": {"enabled": True, "allowed_target_layers": ["contracts", "kernel"],
                         "why": "a module may reference another module only through its Contracts"},
        "code_rules": DEFAULT_CODE_RULES,
        "secret_patterns": [{"id": i, "pattern": p} for i, p in SECRET_PATTERNS],
        "secret_allow": SECRET_ALLOW,
        "limits": LIMITS,
        "protected_paths": profile_answers.get("protected_paths", []),
        "toolchain": {"build": True, "test": True, "format": strict, "vulnerable_packages": strict},
        "warnings_are_errors": strict,
        "documentation": {"paths": _doc_paths(profile_answers), "changelog": (det or {}).get("changelog")},
        "slop": default_slop_config(profile_answers),
        "workflows": {
            "create-feature": {"min_class": "FEATURE", "plan_template": "plan-create-feature.md", "requires_user_approval": True, "requires_new_doc": True},
            "update-feature": {"min_class": "PATCH", "plan_template": "plan-update-feature.md", "requires_user_approval": True, "requires_new_doc": False},
        },
    }
    return rules


def _doc_paths(a):
    """Documentation globs from the docs home: up to and including a 'docs' segment, never a whole source tree."""
    home = str(a.get("docs_home") or "docs/").replace("\\", "/").strip("/")
    if home in ("Other", ".kmg"):
        home = "docs"
    segs = home.split("/")
    if "docs" in [x.lower() for x in segs]:
        i = [x.lower() for x in segs].index("docs")
        home = "/".join(segs[:i + 1])
    return sorted({f"{home}/**", "*.md", ".kmg/*.md"})
