# Created By: Karim-(KaReem Elhlag)-Abdelhady
# certify.ps1 - thin wrapper: runs the evidence-bound certification engine (kmg.py certify).
# (scripts/senior-monitor.ps1 is the separate mechanical pre-check.)
# Finds the repository root by walking up (works from any sub-folder) and writes evidence to <repo>/.kmg/temp.
[CmdletBinding()]
param([string]$Request = '', [switch]$SkipTests)
$py = Get-Command python3 -ErrorAction SilentlyContinue; if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue }
if (-not $py) { Write-Error 'Python 3 is required for kmg.py'; exit 2 }
$args2 = @((Join-Path $PSScriptRoot 'kmg.py'), 'certify')
if ($Request)   { $args2 += @('--request', $Request) }
if ($SkipTests) { $args2 += '--skip-tests' }
& $py.Source @args2
exit $LASTEXITCODE
