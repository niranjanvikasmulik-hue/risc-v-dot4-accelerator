[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $Project,
    [Parameter(Mandatory)]
    [string] $WorkspaceRoot,
    [Parameter(Mandatory)]
    [ValidateSet('smoke', 'dot4', 'regression', 'soc', 'compare', 'matmul', 'timing', 'benchmark')]
    [string] $Suite
)

$ErrorActionPreference = 'Stop'
$workspace = (Resolve-Path -LiteralPath $WorkspaceRoot).Path
$tools = Join-Path $workspace 'work\dot4-toolchain'
$day = @{
    smoke = 'day01'; dot4 = 'day02'; regression = 'day03'; soc = 'day04'; compare = 'day05'
    matmul = 'day06'; timing = 'day07'; benchmark = 'day08'
}[$Suite]
$build = Join-Path $workspace "work\dot4-$day-build"
$logs = Join-Path $Project 'logs'
$python = Join-Path $tools 'python-venv\Scripts\python.exe'
$emulatorBin = Join-Path $tools 'msys64\ucrt64\bin'
$qemu = Join-Path $emulatorBin 'qemu-system-x86_64.exe'
$oldPath = $env:PATH
$oldBytecodeSetting = $env:PYTHONDONTWRITEBYTECODE

if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or
    -not (Test-Path -LiteralPath $qemu -PathType Leaf)) {
    throw 'The portable tools are unavailable. Set -WorkspaceRoot or use the Linux workflow in README.md.'
}

function Get-GuestSection($Lines, $Section) {
    $recording = $false
    $contentsBuffer = [Collections.Generic.List[string]]::new()
    foreach ($line in $Lines) {
        if ($recording -and $line -match "^DOT4_$($Section)_END\s*$") {
            if ($contentsBuffer.Count -gt 0) { return $contentsBuffer.ToArray() }
            break
        }
        if ($recording) { $contentsBuffer.Add($line) }
        if ($line -match "^DOT4_$($Section)_BEGIN\s*$") { $recording = $true }
    }
    throw "Missing complete guest output section $Section"
}

$lockPath = Join-Path $tools 'dot4-guest.lock'
try {
    $lock = [IO.File]::Open($lockPath, 'OpenOrCreate', 'ReadWrite', 'None')
} catch {
    throw "Cannot lock the shared DOT4 guest. Close any other DOT4 run and check access to $lockPath. $($_.Exception.Message)"
}

try {
    New-Item -ItemType Directory -Force -Path $build,$logs | Out-Null
    $env:PYTHONDONTWRITEBYTECODE = '1'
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

    if ($Suite -in @('soc', 'compare', 'matmul', 'timing', 'benchmark')) {
        $prefix = Join-Path $tools 'riscv-host\ucrt64\bin\riscv64-unknown-elf-'
        $builder = Join-Path $Project 'firmware\build_fw.py'
        $firmware = Join-Path $Project "build\$day"
        if ($Suite -eq 'matmul') {
            $source = Join-Path $Project 'firmware\matmul_dot4.S'
            foreach ($matrixK in @(5, 8)) {
                $caseFirmware = Join-Path $firmware "k$matrixK"
                & $python $builder --tool-prefix $prefix --source $source --matrix-k $matrixK --output-dir $caseFirmware
                if ($LASTEXITCODE -ne 0) { throw "Firmware build for K=$matrixK failed ($LASTEXITCODE)" }
            }
        } elseif ($Suite -in @('timing', 'benchmark')) {
            $depths = if ($Suite -eq 'timing') { @(8) } else { @(8, 17) }
            foreach ($matrixK in $depths) {
                $depthFolder = if ($Suite -eq 'timing') { $firmware } else { Join-Path $firmware "k$matrixK" }
                foreach ($kernel in @('scalar', 'dot4')) {
                    $source = Join-Path $Project "firmware\matmul_$kernel.S"
                    $caseFirmware = Join-Path $depthFolder $kernel
                    & $python $builder --tool-prefix $prefix --source $source --matrix-k $matrixK --output-dir $caseFirmware
                    if ($LASTEXITCODE -ne 0) { throw "K=$matrixK firmware build for $kernel failed ($LASTEXITCODE)" }
                }
            }
        } else {
            & $python $builder --tool-prefix $prefix --output-dir $firmware
            if ($LASTEXITCODE -ne 0) { throw "Firmware build failed ($LASTEXITCODE)" }
        }
    }

    $seed = Join-Path $tools "$day-seed.iso"
    $seedBuilder = Join-Path $PSScriptRoot 'create_day01_seed.py'
    & $python $seedBuilder $Project $seed --toolchain-root $tools --suite $Suite
    if ($LASTEXITCODE -ne 0) { throw "Could not create the guest input disc ($LASTEXITCODE)" }

    $fullLog = Join-Path $build "$day-guest.log"
    $qemuArguments = @(
        '-machine', 'q35', '-cpu', 'qemu64,svm=off', '-accel', 'whpx',
        '-m', '2048', '-smp', '2', '-display', 'none', '-monitor', 'none',
        '-serial', 'stdio', '-no-reboot', '-nic', 'user,model=virtio-net-pci',
        '-drive', "file=$disk,format=qcow2,if=virtio",
        '-drive', "file=$seed,format=raw,media=cdrom,readonly=on"
    )
    & $qemu @qemuArguments 2>&1 | Tee-Object -FilePath $fullLog
    if ($LASTEXITCODE -ne 0) { throw "Linux guest failed ($LASTEXITCODE). See $fullLog" }

    $lines = Get-Content -LiteralPath $fullLog
    $exitMarker = "DOT4_$($day.ToUpperInvariant())_EXIT=0"
    if (-not ($lines -match "^$exitMarker\s*$")) {
        throw "The $Suite test did not finish successfully. See $fullLog"
    }

    $files = if ($Suite -eq 'smoke') {
        [ordered]@{
            SMOKE = 'day01-verilator-smoke.log'
            REFERENCE = 'day01-reference.log'
            VERSIONS = 'day01-linux-tool-versions.txt'
        }
    } elseif ($Suite -eq 'dot4') {
        [ordered]@{
            DOT4 = 'day02-verilator-dot4.log'
            RESULTS = 'day02-results.xml'
            VCD = 'day02-dot4.vcd'
            VERSIONS = 'day02-linux-tool-versions.txt'
        }
    } elseif ($Suite -eq 'regression') {
        [ordered]@{
            REGRESSION = 'day03-verilator-regression.log'
            RESULTS = 'day03-results.xml'
            VCD = 'day03-dot4-regression.vcd'
            VERSIONS = 'day03-linux-tool-versions.txt'
        }
    } elseif ($Suite -eq 'soc') {
        [ordered]@{
            SOC = 'day04-verilator-soc.log'
            RESULTS = 'day04-results.xml'
            VCD = 'day04-pcpi.vcd'
            VERSIONS = 'day04-linux-tool-versions.txt'
        }
    } elseif ($Suite -eq 'matmul') {
        $matrixFiles = [ordered]@{ VERSIONS = 'day06-linux-tool-versions.txt' }
        foreach ($matrixK in @(5, 8)) {
            foreach ($mode in @('serial', 'parallel')) {
                $key = 'K{0}_{1}' -f $matrixK, $mode.ToUpperInvariant()
                $stem = 'day06-k{0}-{1}' -f $matrixK, $mode
                $matrixFiles[$key] = "$stem.log"
                $matrixFiles["$($key)_RESULTS"] = "$stem.xml"
            }
        }
        $matrixFiles
    } elseif ($Suite -eq 'timing') {
        $timingFiles = [ordered]@{ VERSIONS = 'day07-linux-tool-versions.txt' }
        foreach ($mode in @('scalar', 'serial-dot4', 'parallel-dot4')) {
            $key = $mode.ToUpperInvariant().Replace('-', '_')
            $timingFiles[$key] = "day07-$mode.log"
            $timingFiles["$($key)_RESULTS"] = "day07-$mode.xml"
        }
        $timingFiles
    } elseif ($Suite -eq 'benchmark') {
        $benchmarkFiles = [ordered]@{ VERSIONS = 'day08-linux-tool-versions.txt' }
        foreach ($matrixK in @(8, 17)) {
            foreach ($trial in @(1, 2)) {
                foreach ($mode in @('scalar', 'serial-dot4', 'parallel-dot4')) {
                    $key = 'K{0}_R{1}_{2}' -f $matrixK, $trial, $mode.ToUpperInvariant().Replace('-', '_')
                    $stem = 'day08-k{0}-r{1}-{2}' -f $matrixK, $trial, $mode
                    $benchmarkFiles[$key] = "$stem.log"
                    $benchmarkFiles["$($key)_RESULTS"] = "$stem.xml"
                }
            }
        }
        $benchmarkFiles
    } else {
        $comparisonFiles = [ordered]@{ VERSIONS = 'day05-linux-tool-versions.txt' }
        foreach ($kind in @('unit', 'soc')) {
            foreach ($mode in @('serial', 'parallel')) {
                $key = "$($kind.ToUpperInvariant())_$($mode.ToUpperInvariant())"
                $stem = "day05-$kind-$mode"
                $comparisonFiles[$key] = "$stem.log"
                $comparisonFiles["${key}_RESULTS"] = "$stem.xml"
                $comparisonFiles["${key}_VCD"] = "$stem.vcd"
            }
        }
        $comparisonFiles
    }
    $sections = @{}
    foreach ($section in $files.Keys) {
        $sections[$section] = Get-GuestSection $lines $section
    }
    foreach ($section in $files.Keys) {
        $encoding = if ($section -eq 'VCD' -or $section.EndsWith('_VCD')) { 'ascii' } else { 'utf8' }
        $destination = Join-Path $logs $files[$section]
        $sections[$section] | Set-Content -LiteralPath $destination -Encoding $encoding
    }
    if ($Suite -eq 'benchmark') {
        $collector = Join-Path $Project 'benchmark_cycles.py'
        $csv = Join-Path $firmware 'cycles.csv'
        & $python $collector --logs $logs --firmware $firmware --output $csv
        if ($LASTEXITCODE -ne 0) { throw "Benchmark verification failed ($LASTEXITCODE)" }
    }
} finally {
    $env:PATH = $oldPath
    $env:PYTHONDONTWRITEBYTECODE = $oldBytecodeSetting
    $lock.Dispose()
}
