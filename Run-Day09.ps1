[CmdletBinding()]
param(
    [string] $WorkspaceRoot = (Join-Path $PSScriptRoot '..\..'),
    [string] $OutputDir = (Join-Path $PSScriptRoot 'build\day09')
)

$ErrorActionPreference = 'Stop'
$workspace = (Resolve-Path -LiteralPath $WorkspaceRoot).Path
$fpgaTools = Join-Path $workspace 'work\dot4-day09-tools'
$scripts = Join-Path $fpgaTools 'venv\Scripts'
$python = Join-Path $scripts 'python.exe'
$yosys = Join-Path $scripts 'yowasp-yosys.exe'
$nextpnr = Join-Path $scripts 'yowasp-nextpnr-ecp5.exe'
foreach ($tool in @($python, $yosys, $nextpnr)) {
    if (-not (Test-Path -LiteralPath $tool -PathType Leaf)) {
        throw "Missing $tool. Follow the Day 9 environment setup in README.md."
    }
}

$cacheSetting = $env:YOWASP_CACHE_DIR
try {
    $env:YOWASP_CACHE_DIR = Join-Path $fpgaTools 'cache'
    $runner = Join-Path $PSScriptRoot 'run_day09.py'
    & $python $runner --yosys $yosys --nextpnr $nextpnr --output-dir $OutputDir
    if ($LASTEXITCODE -ne 0) { throw "Day 9 flow failed ($LASTEXITCODE)." }
} finally {
    $env:YOWASP_CACHE_DIR = $cacheSetting
}
