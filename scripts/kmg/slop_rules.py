# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""Anti-slop rule set (ANTI_SLOP.md is the human side). Stored in .kmg/rules.json under "slop" at onboarding;
projects onboarded before 2.6.0 use these defaults until they re-onboard. Every rule names the defect it prevents.
severity: error stops the run (before build and tests), warn is residue that must be fixed or accepted with owner + expiry.
Patterns are judged on ADDED lines only (git diff against the request start), so legacy code does not drown the signal.
A line with `kmg:allow-slop <rule-id> <reason>` is skipped: the reason is the audit trail."""

CODE_EXTS = [".cs", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".dart", ".py", ".kt", ".swift"]
UI_EXTS = [".tsx", ".jsx", ".vue", ".svelte", ".html", ".css", ".scss", ".less", ".dart", ".xaml", ".razor", ".cshtml"]
STRING_EXTS = [".tsx", ".jsx", ".vue", ".svelte", ".html", ".dart", ".razor", ".cshtml", ".arb", ".resx"]
TEXT_EXTS = [".md", ".txt", ".rst"]
I18N_PATHS = r"(/|^)(locales?|i18n|l10n|lang|translations?)/"
TEST_PATHS = r"(?i)(/|^)(tests?|__tests__|spec|fixtures?|e2e|stories)(/|$)|\.(test|spec|stories)\.|Tests?\.cs$|_test\.dart$"
TOKEN_FILES = r"(?i)(tokens?|theme|colou?rs?|palette|variables|design[-_]?system|tailwind\.config)[^/]*$"
# Files that define or quote the rules themselves (this package, the standard) are never judged by them.
SELF_ALLOW = [r"(?i)ANTI_SLOP\.md$", r"(?i)UI_UX_WORKFLOW\.md$", r"slop_rules\.py$", r"slop\.py$", r"(?i)templates/(ui-|plan-|review-)"]

EMOJI = "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]"

DEFAULT_SLOP_RULES = [
    # --- leftovers of a generator: always wrong in a repository
    {"id": "slop-ai-artifact", "surface": "any", "severity": "error", "exts": "*",
     "pattern": r"(?i)\bas an ai\b|i hope this helps|here(?:'s| is) the (?:updated|complete|full|revised) (?:code|file|version)|"
                r"\bcertainly!|great question|(?:/|#)\s*\.\.\.\s*(?:existing|rest of|remaining|other) (?:code|implementation|methods?)|"
                r"your (?:code|logic|implementation) (?:goes )?here|implement(?:ation)? (?:goes )?here|add (?:your|more) (?:logic|code) here",
     "why": "generator leftovers: a placeholder or chat phrase shipped as code or text"},
    {"id": "slop-placeholder-data", "surface": "any", "severity": "error", "exts": "*", "allow": [TEST_PATHS],
     "pattern": r"(?i)lorem ipsum|\bjohn doe\b|\bjane doe\b|\bfoo@bar\b|\btest@test\.com\b|\bexample@example\b|\bacme (?:corp|inc)\b|\b123 main st",
     "why": "placeholder data outside tests: real screens and docs use real or explicitly-sample data"},
    {"id": "slop-commented-code", "surface": "code", "severity": "error", "exts": CODE_EXTS,
     "pattern": r"^\s*(?://|#)\s*(?:var|let|const|final|if|for|foreach|while|return|await|public|private|protected|using|import|"
                r"def|class|new)\b.*[;{)\]]\s*$",
     "why": "commented-out code: delete it, git keeps history"},
    {"id": "slop-unowned-marker", "surface": "code", "severity": "error", "exts": CODE_EXTS,
     "pattern": r"\b(?:TODO|FIXME|HACK|XXX)\b(?!\s*\([^)]+\))",
     "why": "TODO without an owner, e.g. TODO(karim, #123): silent debt"},
    # In prose the word "TODO" is often just talked about; only a line that IS a marker counts.
    {"id": "slop-unowned-marker", "surface": "text", "severity": "error", "exts": TEXT_EXTS,
     "pattern": r"^\s*(?:[-*]\s+|#+\s+|<!--\s*)?(?:TODO|FIXME|TBD)\b(?!\s*\([^)]+\))",
     "why": "TODO without an owner, e.g. TODO(karim, #123): silent debt"},
    {"id": "slop-narrating-comment", "surface": "code", "severity": "warn", "exts": CODE_EXTS,
     "pattern": r"(?i)^\s*(?://|#)\s*(?:this (?:function|method|class|code|line)\b|the following (?:code|function|method)|"
                r"initiali[sz]e the\b|loop (?:through|over) the\b|increment the\b|return the result|call the\b|check if the\b|"
                r"create a new\b|set the value)",
     "why": "comment narrates WHAT the code says; comments explain WHY or are deleted"},
    {"id": "slop-generic-type-name", "surface": "code", "severity": "warn", "exts": CODE_EXTS,
     "pattern": r"\b(?:class|interface|record|struct|enum|mixin)\s+\w*(?:Helper|Helpers|Manager|Util|Utils|Utility|Stuff|Misc|Common|Base2|New|Temp)\b",
     "why": "a name that says nothing about the domain (Helper/Manager/Utils): name the responsibility"},
    {"id": "slop-generic-variable", "surface": "code", "severity": "warn", "exts": CODE_EXTS,
     "pattern": r"\b(?:var|let|const|final|auto)\s+(?:data|data2|temp|tmp|obj|foo|bar|baz|stuff|thing|result2|res2|x1)\s*[=:;]",
     "why": "a variable named data/temp/obj hides what it holds"},
    {"id": "slop-swallowed-error", "surface": "code", "severity": "error", "exts": [".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".dart", ".py"],
     "pattern": r"catch\s*(?:\([^)]*\))?\s*\{\s*\}|\.catch\(\s*\(\s*\w*\s*\)\s*=>\s*(?:\{\s*\}|null|undefined)\s*\)|except(?:\s+\w+)?\s*:\s*pass\b",
     "why": "an error swallowed silently: handle it, surface it, or let it fail"},
    {"id": "slop-debug-output", "surface": "code", "severity": "error", "exts": [".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".dart"],
     "allow": [TEST_PATHS], "pattern": r"\bconsole\.(?:log|debug|dir)\(|^\s*print\(",
     "why": "debug output left in shipped code: use the project's logger"},
    {"id": "slop-ts-any", "surface": "code", "severity": "warn", "exts": [".ts", ".tsx", ".vue"], "allow": [TEST_PATHS],
     "pattern": r":\s*any\b|\bas\s+any\b|<any>",
     "why": "`any` turns the type checker off: type the boundary"},
    # --- UI
    {"id": "slop-ui-emoji", "surface": "ui", "severity": "error", "exts": STRING_EXTS + [".json"], "only": r"(?i)\.(tsx|jsx|vue|svelte|html|dart|razor|cshtml|arb|resx)$|" + I18N_PATHS,
     "pattern": EMOJI, "why": "emoji as UI decoration or status: use the design system's icons and words"},
    {"id": "slop-ui-vague-error", "surface": "ui", "severity": "error", "exts": STRING_EXTS + [".json", ".ts", ".js"], "only": r"(?i)\.(tsx|jsx|vue|svelte|html|dart|razor|cshtml|arb|resx)$|" + I18N_PATHS,
     "pattern": r"(?i)[\"'`>]\s*(?:something went wrong|an error (?:has )?occurred|oops[!.]*|unknown error|error!|حدث خطأ ما|حدث خطأ غير متوقع)\s*[.!]?\s*[\"'`<]",
     "why": "an error message that says nothing: say what failed and what the user can do next"},
    {"id": "slop-ui-zindex", "surface": "ui", "severity": "error", "exts": UI_EXTS + [".ts", ".js"],
     "pattern": r"z-index\s*:\s*\d{4,}|zIndex\s*:\s*\d{4,}|\bz-\[\d{4,}\]", "why": "z-index arms race: use the layering scale of the design system"},
    {"id": "slop-ui-important", "surface": "ui", "severity": "warn", "exts": [".css", ".scss", ".less", ".html", ".vue", ".svelte"],
     "pattern": r"!important\b", "why": "!important hides a specificity problem"},
    {"id": "slop-ui-raw-color", "surface": "ui", "severity": "warn", "exts": UI_EXTS, "allow": [TOKEN_FILES],
     "pattern": r"(?<![\w&])#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b(?![\w-])|\bColor\(0x[0-9A-Fa-f]{8}\)|\brgba?\(\s*\d",
     "why": "a raw color outside the token/theme files: the palette has one source"},
    {"id": "slop-ui-ai-gradient", "surface": "ui", "severity": "warn", "exts": UI_EXTS + [".ts", ".js"],
     "pattern": r"(?i)linear-gradient\([^)]*(?:purple|violet|indigo|#8b5cf6|#7c3aed|#a855f7|#6366f1)|\bfrom-(?:purple|violet|indigo|fuchsia)-\d{3}\b",
     "why": "the default purple gradient: decoration that is not the brand"},
    {"id": "slop-ui-inline-style", "surface": "ui", "severity": "warn", "exts": [".tsx", ".jsx", ".vue", ".html", ".razor", ".cshtml"],
     "pattern": r"\bstyle=\{\{|\bstyle=\"[^\"]{25,}\"", "why": "inline styles bypass the design system"},
    # --- text: documentation, UI copy, records
    {"id": "slop-unproven-claim", "surface": "text", "severity": "error", "exts": TEXT_EXTS + STRING_EXTS + [".json"],
     "unless": r"`[^`]+`|\b\d+\s*(?:/\s*\d+|passed|tests?|failed|ms|s\b|%)",
     "pattern": r"(?i)\bfully tested\b|\bproduction[- ]ready\b|\b100% (?:working|coverage|tested)\b|\bbug[- ]free\b|\bworks perfectly\b|"
                r"\ball tests pass(?:ed)?\b|تم التحقق بالكامل|جاهز للإنتاج|شغال 100|بدون أي أخطاء",
     "why": "a claim without its evidence (command, numbers): state the run or drop the claim"},
]

# Filler and marketing phrases: judged in documentation, UI copy (strings, i18n), records, closing reports and commit messages.
DEFAULT_PHRASES = {
    "en": ["seamless", "seamlessly", "leverage", "leveraging", "cutting-edge", "state-of-the-art", "world-class", "best-in-class",
           "delve", "in today's fast-paced", "it's worth noting", "it is worth noting", "it is important to note", "game-changer",
           "game changer", "unlock the power", "harness the power", "elevate your", "next-level", "revolutionize", "effortlessly",
           "blazing fast", "enterprise-grade", "bulletproof", "robust and scalable", "comprehensive solution", "in conclusion",
           "a testament to", "plethora"],
    "ar": ["بشكل احترافي", "حل متكامل", "بكل سهولة ويسر", "تجربة مستخدم سلسة", "بشكل سلس", "على أعلى مستوى", "أحدث التقنيات",
           "ثورة في", "لا مثيل له", "نقلة نوعية", "في عالمنا المتسارع", "تجدر الإشارة إلى", "من الجدير بالذكر", "وفي الختام"],
}

# Commit subjects that say nothing (after an optional conventional prefix "type(scope): ").
GENERIC_COMMIT = r"(?i)^(?:update[sd]?|fix(?:es|ed)?|change[sd]?|wip|misc|minor (?:changes|fixes|updates)|improvements?|refactor(?:ing)?|cleanup|clean up|stuff|final|done|edits?|tweaks?|more changes|changes|work|save|commit)\s*\.?$"

UI_GLOBS = ["*.tsx", "*.jsx", "*.vue", "*.svelte", "*.html", "*.css", "*.scss", "*.less", "*.dart", "*.xaml", "*.razor", "*.cshtml",
            "*.arb", "**/locales/**", "**/i18n/**", "**/l10n/**"]


def default_slop_config(answers=None):
    a = answers or {}
    return {
        "enabled": True,
        "rules": DEFAULT_SLOP_RULES,
        "phrases": DEFAULT_PHRASES,
        "phrase_exts": TEXT_EXTS + STRING_EXTS,
        "phrase_paths": [I18N_PATHS],
        "phrase_severity": "error",
        "self_allow": SELF_ALLOW,
        "generic_commit": GENERIC_COMMIT,
        "min_commit_subject": 12,
        "ui_globs": UI_GLOBS,
        "ui_evidence": a.get("ui_evidence", "Required (UNVERIFIED if no tool)"),
        "design_tokens": a.get("design_tokens", "Detect token/theme files"),
    }
