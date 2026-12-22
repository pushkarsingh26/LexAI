$ErrorActionPreference = 'Stop'
& python (Join-Path $PSScriptRoot 'scripts/setup_lexai.py') launch
exit $LASTEXITCODE
