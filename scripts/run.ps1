param(
    [ValidateSet('doctor','release-test','api-test','geometry','build','build-and-serve','validate','serve')]
    [string]$Mode = 'build-and-serve',
    [switch]$AssumeMm,
    [string]$HostAddress = '127.0.0.1',
    [int]$Port = 8000
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $Root
$PythonArgs = @('scripts/project.py', '--mode', $Mode, '--host', $HostAddress, '--port', "$Port")
if ($AssumeMm) { $PythonArgs += '--assume-mm' }
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 @PythonArgs
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python @PythonArgs
} else {
    throw 'Python 3 is required. Run scripts/setup.ps1 after installing Python.'
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
