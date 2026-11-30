# Created By: Karim-(KaReem Elhlag)-Abdelhady
# PowerShell shim: scripts/kmg.ps1 onboard | verify [--full] | request ... | certify
$py = Get-Command python3 -ErrorAction SilentlyContinue; if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue }
if (-not $py) { Write-Error 'Python 3 is required (https://www.python.org).'; exit 2 }
& $py.Source (Join-Path $PSScriptRoot 'kmg.py') @args
exit $LASTEXITCODE
