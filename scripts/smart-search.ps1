# Created By: Karim-(KaReem Elhlag)-Abdelhady
# smart-search.ps1 - targeted symbol/content search (search first, read second).
# Total output is capped at -MaxResults lines (not per file). Tools: ripgrep, else git grep.
#
# Usage:
#   scripts/smart-search.ps1 -Pattern "UniqueConstraintException"
#   scripts/smart-search.ps1 -Pattern "IClock" -Path src -Glob "*.cs" -Context 2 -MaxResults 20

param(
    [Parameter(Mandatory = $true)][string]$Pattern,
    [string]$Path = '.',
    [string]$Glob,
    [int]$MaxResults = 15,
    [int]$Context = 0,
    [switch]$IgnoreCase
)
$ErrorActionPreference = 'Stop'

if (Get-Command rg -ErrorAction SilentlyContinue) {
    $rgArgs = @($Pattern, $Path, '--line-number', '--glob', '!**/bin/**', '--glob', '!**/obj/**', '--glob', '!**/node_modules/**')
    if ($Glob)       { $rgArgs += @('--glob', $Glob) }
    if ($IgnoreCase) { $rgArgs += '-i' }
    if ($Context -gt 0) { $rgArgs += @('-C', $Context) }
    $lines = & rg @rgArgs
}
elseif (Get-Command git -ErrorAction SilentlyContinue) {
    $gArgs = @('grep', '-n')
    if ($IgnoreCase) { $gArgs += '-i' }
    if ($Context -gt 0) { $gArgs += @('-C', $Context) }
    $gArgs += @($Pattern, '--', $(if ($Glob) { "$Path/$Glob" } else { $Path }))
    $lines = & git @gArgs
}
else { throw 'Neither ripgrep (rg) nor git is available.' }

$total = @($lines).Count
@($lines) | Select-Object -First $MaxResults
Write-Host ''
Write-Host "[budget] showing $([Math]::Min($total,$MaxResults)) of $total line(s). Read a bounded window around the decisive hit, never the whole file." -ForegroundColor DarkGray
