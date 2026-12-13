# Created By: Karim-(KaReem Elhlag)-Abdelhady
# Validates the skill package shape: required files, version consistency, secret patterns, local-only files not tracked.
[CmdletBinding()]
param([string]$Root = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$required = @('SKILL.md','PLAYBOOK.md','QUALITY_GATES.md','PERFORMANCE.md','NETWORK_AND_JOBS.md','README.md','SUMMARY.md',
  'SENIOR_MONITOR.md','MULTI_AGENT_ORCHESTRATION.md','REQUEST_LIFECYCLE.md','FEATURE_WORKFLOWS.md','ONBOARDING.md','TEAM_WORKFLOW.md','STACK_RULES.md','VERSION',
  'templates/structure.md','templates/business.md','templates/workflow.md','templates/feature-review.md','templates/plan-create-feature.md','templates/plan-update-feature.md','templates/review-feature.md','templates/ui-brief.md','templates/ui-review.md','templates/team.md','ANTI_SLOP.md','UI_UX_WORKFLOW.md','CLEAN_FRONTEND.md','scripts/kmg.py','scripts/kmg/slop.py','scripts/kmg/slop_rules.py')
$missing = @($required | Where-Object { -not (Test-Path (Join-Path $Root $_)) })
if ($missing.Count -gt 0) { Write-Error ('Missing required files: ' + ($missing -join ', ')); exit 1 }

$version = (Get-Content (Join-Path $Root 'VERSION') -Raw).Trim()
foreach ($f in 'SKILL.md','README.md','SUMMARY.md') {
    if ((Get-Content (Join-Path $Root $f) -Raw) -notmatch [regex]::Escape($version)) { Write-Error "$f does not mention version $version"; exit 1 }
}

# Local-only files are fine on disk (git-ignored); they must never be tracked.
if (Get-Command git -ErrorAction SilentlyContinue) {
    $tracked = @(& git -C $Root ls-files -- project.config.json field-lessons.md 2>$null)
    if ($tracked.Count -gt 0) { Write-Error ('Local-only files are tracked by git: ' + ($tracked -join ', ')); exit 1 }
}

$secretPatterns = @('AKIA[0-9A-Z]{16}','-----BEGIN (RSA|OPENSSH|EC) PRIVATE KEY-----','(?i)password\s*[:=]\s*[''"][^''"<\s]{4,}[''"]')
$files = Get-ChildItem -Path $Root -File -Recurse | Where-Object { $_.FullName -notmatch '[\\/](temp|\.git)[\\/]' -and $_.Name -notin 'project.config.json','field-lessons.md' }
foreach ($pattern in $secretPatterns) {
    $hit = $files | Select-String -Pattern $pattern -List | Select-Object -First 1
    if ($hit) { Write-Error "Potential secret ($pattern) in $($hit.Path)"; exit 1 }
}
Write-Output 'QUALITY_GATES_VALIDATION=PASS'
Write-Output "VERSION=$version REQUIRED_FILES=$($required.Count) SECRET_PATTERNS_CHECKED=$($secretPatterns.Count)"
