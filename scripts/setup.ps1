$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $Root
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 scripts/bootstrap_env.py @args
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python scripts/bootstrap_env.py @args
} else {
    throw 'Python 3 is required. Install Python from python.org and enable the launcher/PATH option.'
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
