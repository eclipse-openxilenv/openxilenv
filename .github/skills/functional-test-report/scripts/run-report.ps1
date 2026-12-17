<#
.SYNOPSIS
    Runs OpenXilEnv functional tests like the "Test OpenXilEnv installation" step in
    .github/workflows/build.yml and writes a self-contained pytest-html report.

.EXAMPLE
    .\run-report.ps1 -Scope functional
    .\run-report.ps1 -Scope blackboard -Tests test/functional/test_blackboard.py
    .\run-report.ps1 -Scope functional -Tests "test/functional/test_basic.py::test_environment_variables"
#>
[CmdletBinding()]
param(
    # Report folder and filename prefix under reports/, e.g. "functional" or "blackboard".
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[a-z0-9][a-z0-9_-]*$')]
    [string]$Scope,

    # Pytest node IDs or paths. Empty runs the whole suite, exactly as build.yml does.
    [string[]]$Tests = @(),

    # Defaults to $env:OPENXILENV_INSTALLATION_PATH, then the conftest.py fallback.
    [string]$InstallationPath,

    # Skip the venv/pip setup when the environment is already prepared.
    [switch]$SkipInstall
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path
Set-Location $repoRoot

# Windows PowerShell 5.1 turns redirected stderr of native commands into errors, which would
# abort on harmless warnings (e.g. pip/setuptools). Run them with 'Continue' and judge by exit code.
function Invoke-Native {
    param([string]$Exe, [string[]]$Arguments)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $Exe @Arguments 2>&1 | ForEach-Object { Write-Host "$_" }
        return $LASTEXITCODE
    }
    finally { $ErrorActionPreference = $previous }
}

if (-not $InstallationPath) { $InstallationPath = $env:OPENXILENV_INSTALLATION_PATH }
# Same fallback as the xilEnv_installation_path fixture in test/functional/conftest.py.
if (-not $InstallationPath) { $InstallationPath = Join-Path (Split-Path (Split-Path $repoRoot)) 'tools\openxilenv' }
if (-not (Test-Path $InstallationPath -PathType Container)) {
    throw "OpenXilEnv installation not found: $InstallationPath. Set -InstallationPath or OPENXILENV_INSTALLATION_PATH."
}
$env:OPENXILENV_INSTALLATION_PATH = (Resolve-Path $InstallationPath).Path

$python = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not $SkipInstall) {
    if (-not (Test-Path $python)) {
        if (Invoke-Native 'python' @('-m', 'venv', '.venv')) { throw 'venv creation failed' }
    }
    foreach ($pipArgs in @(
            @('--upgrade', 'pip'),
            @('-r', './requirements.txt'),
            @('./python-api'),
            @('pytest-html'))) {
        if (Invoke-Native $python (@('-m', 'pip', 'install', '--quiet') + $pipArgs)) {
            throw "pip install $($pipArgs -join ' ') failed"
        }
    }
}

$reportDir = Join-Path $repoRoot "reports\$Scope"
New-Item -ItemType Directory -Force -Path $reportDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$reportPath = Join-Path $reportDir "$Scope-$stamp.html"
$suffix = 1
while (Test-Path $reportPath) {
    $reportPath = Join-Path $reportDir "$Scope-$stamp-$suffix.html"
    $suffix++
}

$Tests = @($Tests | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$pytestArgs = @('-vv', '-n', '1') + $Tests
$command = 'pytest ' + ($pytestArgs -join ' ')

# html_duration_ms (next to this script) shows every duration in milliseconds.
$env:PYTHONPATH = if ($env:PYTHONPATH) { "$PSScriptRoot;$env:PYTHONPATH" } else { $PSScriptRoot }

# --log-level=DEBUG captures log records so they appear in the report next to stdout/stderr.
$fullArgs = @('-m', 'pytest') + $pytestArgs + @(
    "--html=$reportPath", '--self-contained-html',
    '--log-level=DEBUG', '-p', 'html_duration_ms',
    '--metadata', 'OpenXilEnv installation', $env:OPENXILENV_INSTALLATION_PATH
)

Write-Host "Running: $command"
$exitCode = Invoke-Native $python $fullArgs
Write-Host "REPORT: $reportPath"
Write-Host "PYTEST_EXIT_CODE: $exitCode"
exit $exitCode
