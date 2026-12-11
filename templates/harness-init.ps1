# Session start for a KMG harness project. Run it first; it shows where the last session stopped and whether the base still works.
# Add the project's own bring-up (containers, database, seed) BELOW the marker, one command per line, and stop on the first failure.
$ErrorActionPreference = 'Stop'
$root = (git rev-parse --show-toplevel)
Set-Location $root
$kmg = Get-ChildItem -Path $env:KMG_SKILL_DIR, "$HOME\source\repos\kmg-agent-skill" -Filter kmg.py -Recurse -Depth 2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $kmg) { throw 'kmg.py not found: set KMG_SKILL_DIR to the kmg-agent-skill folder' }
git status --short
python $kmg.FullName harness status
python $kmg.FullName harness next
# --- project bring-up below this line ---
