[CmdletBinding()]
param(
    [ValidateSet('Verilator', 'Icarus')]
    [string] $Simulator = 'Verilator',
    [string] $WorkspaceRoot = (Join-Path $PSScriptRoot '..\..')
)

$ErrorActionPreference = 'Stop'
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

function Save-GuestSection($Lines, $Section, $Destination) {
    $recording = $false
    $contents = foreach ($line in $Lines) {
        if ($line -match "^DOT4_${Section}_END\s*$") { break }
        if ($recording) { $line }
        if ($line -match "^DOT4_${Section}_BEGIN\s*$") { $recording = $true }
    }
    if (-not $contents) { throw "Missing guest output section $Section" }
    $contents | Set-Content -LiteralPath $Destination -Encoding utf8
}

try {
    $env:PYTHONDONTWRITEBYTECODE = '1'
    if ($Simulator -eq 'Icarus') {
        $env:PATH = "$(Join-Path $workspace 'work\gpu-tools\ucrt64\bin');$oldPath"
        & $python (Join-Path $PSScriptRoot 'run_day01.py') --sim icarus --build-dir (Join-Path $build 'windows-runner') 2>&1 |
            Tee-Object -FilePath (Join-Path $logs 'day01-icarus-smoke.log')
        if ($LASTEXITCODE -ne 0) { throw "Icarus smoke run failed ($LASTEXITCODE)" }
        return
    }

    $emulatorBin = Join-Path $tools 'msys64\ucrt64\bin'
    $env:PATH = "$emulatorBin;$oldPath"
    $image = Join-Path $tools 'nocloud_alpine-3.23.4-x86_64-bios-cloudinit-r0.qcow2'
    $disk = Join-Path $tools 'dot4-day01-guest.qcow2'
    if (-not (Test-Path -LiteralPath $disk -PathType Leaf)) {
        $expected = ((Get-Content -LiteralPath "$image.sha512" -Raw).Trim() -split '\s+')[0]
        if ((Get-FileHash -LiteralPath $image -Algorithm SHA512).Hash -ne $expected) {
            throw 'The Alpine base image did not match its published SHA-512 digest'
        }
        & (Join-Path $emulatorBin 'qemu-img.exe') create -f qcow2 -F qcow2 -b $image $disk 8G
        if ($LASTEXITCODE -ne 0) { throw "Could not create the guest disk ($LASTEXITCODE)" }
    }

    $seed = Join-Path $tools 'day01-seed.iso'
    $seedBuilder = Join-Path $PSScriptRoot 'tools\windows\create_day01_seed.py'
    & $python $seedBuilder $PSScriptRoot $seed --toolchain-root $tools
    if ($LASTEXITCODE -ne 0) { throw "Could not create the guest input disc ($LASTEXITCODE)" }

    $fullLog = Join-Path $build 'day01-guest.log'
    & (Join-Path $emulatorBin 'qemu-system-x86_64.exe') `
        -machine q35 -cpu 'qemu64,svm=off' -accel whpx `
        -m 2048 -smp 2 -display none -monitor none -serial stdio `
        -no-reboot -nic 'user,model=virtio-net-pci' `
        -drive "file=$disk,format=qcow2,if=virtio" `
        -drive "file=$seed,format=raw,media=cdrom,readonly=on" 2>&1 | Tee-Object -FilePath $fullLog
    if ($LASTEXITCODE -ne 0) { throw "Linux guest failed ($LASTEXITCODE). See $fullLog" }

    $lines = Get-Content -LiteralPath $fullLog
    if (-not ($lines -match '^DOT4_DAY01_EXIT=0\s*$')) { throw "The smoke test did not finish successfully. See $fullLog" }
    Save-GuestSection $lines 'SMOKE' (Join-Path $logs 'day01-verilator-smoke.log')
    Save-GuestSection $lines 'REFERENCE' (Join-Path $logs 'day01-reference.log')
    Save-GuestSection $lines 'VERSIONS' (Join-Path $logs 'day01-linux-tool-versions.txt')
} finally {
    $env:PATH = $oldPath
    $env:PYTHONDONTWRITEBYTECODE = $oldBytecodeSetting
}
