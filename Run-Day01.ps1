[CmdletBinding()]
param(
    [ValidateSet('Verilator', 'Icarus')]
    [string] $Simulator = 'Verilator',
    [string] $WorkspaceRoot = (Join-Path $PSScriptRoot '..\..')
)

$ErrorActionPreference = 'Stop'
if ($Simulator -eq 'Verilator') {
    $runner = Join-Path $PSScriptRoot 'tools\windows\Run-Dot4Guest.ps1'
    & $runner -Project $PSScriptRoot -WorkspaceRoot $WorkspaceRoot -Suite smoke
    return
}

$workspace = (Resolve-Path -LiteralPath $WorkspaceRoot).Path
$tools = Join-Path $workspace 'work\dot4-toolchain'
$build = Join-Path $workspace 'work\dot4-day01-build'
$logs = Join-Path $PSScriptRoot 'logs'
$python = Join-Path $tools 'python-venv\Scripts\python.exe'
$oldPath = $env:PATH
$oldBytecodeSetting = $env:PYTHONDONTWRITEBYTECODE

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'The Day 1 portable tools are unavailable. Set -WorkspaceRoot or use the Linux workflow in README.md.'
}
New-Item -ItemType Directory -Force -Path $build,$logs | Out-Null

try {
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $env:PATH = "$(Join-Path $workspace 'work\gpu-tools\ucrt64\bin');$oldPath"
    & $python (Join-Path $PSScriptRoot 'run_day01.py') --sim icarus --build-dir (Join-Path $build 'windows-runner') 2>&1 |
        Tee-Object -FilePath (Join-Path $logs 'day01-icarus-smoke.log')
    if ($LASTEXITCODE -ne 0) { throw "Icarus smoke run failed ($LASTEXITCODE)" }
} finally {
    $env:PATH = $oldPath
    $env:PYTHONDONTWRITEBYTECODE = $oldBytecodeSetting
}
