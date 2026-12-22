param([string]$Cache)
$ErrorActionPreference = 'Stop'
$arguments = @('install')
if ($Cache) { $arguments += @('--cache', $Cache) }
& python (Join-Path $PSScriptRoot 'scripts/setup_lexai.py') @arguments
exit $LASTEXITCODE
