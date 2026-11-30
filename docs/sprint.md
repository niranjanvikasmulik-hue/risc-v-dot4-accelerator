# Sprint history and individual reruns

Day 1 establishes the simulation workflow and signed INT8 reference arithmetic. The smoke design is an 8-bit register. Its cocotb test checks reset priority, capture, hold, and reset after a write. The DOT4 reference model supplies expected values for the datapath tests.

Day 2 adds the serial DOT4 unit. It multiplies four pairs of signed INT8 lanes, adds the enabled products, and returns a signed 32-bit result over a ready/valid interface. One multiplier is reused over four arithmetic clocks. The first response is valid four clocks after request acceptance.

Day 3 adds a scoreboard regression for all 16 lane masks, both signed extremes, and 16 seeded operand pairs. It checks stable results under three clocks of backpressure and cancels an in-flight request on reset. The test calls the existing Python reference on accepted requests and compares words on accepted responses.

Day 4 boots an RV32 PicoRV32 core and runs a custom DOT4 instruction over PCPI. The integrated test checks one writeback and one RAM store of 65,536 at 0x10000200, the two marker writes, and continued execution without a trap.

Day 5 adds a four-multiplier mode selected with PARALLEL=1. Both modes pass the same scoreboard and PicoRV32 firmware test. From the accepted request edge to first valid with response ready high, serial mode takes four clocks and parallel mode takes two.

Day 6 runs a signed INT8 matrix multiply on PicoRV32. Both DOT4 modes produce all 16 INT32 outputs for K=5 with nonzero tail padding and for the K=8 fixture used by the next milestone.

Day 7 adds an RV32M scalar baseline using signed byte loads and PicoRV32's fast multiplier. The timing test compares one K=8 trial per mode and counts rising edges between accepted start and done writes.

Day 8 repeats the scalar, serial DOT4, and parallel DOT4 measurements at K=8 and K=17. The benchmark collector checks both trials for each mode before publishing a CSV with job cycles and speedup versus scalar at the same K.

Day 9 maps and routes the registered DOT4 unit on the Lattice ECP5 LFE5U-25F, CABGA256, speed grade 6. Both modes pass the 50 MHz target. The FPGA comparison reports synthesized resources and the routed register-to-register clock limit.

## Day 1–10 schedule and results

| Day | Schedule PDF |
| --- | --- |
| 1 | [Simulation setup](schedule/day-01-dec-09-simulation-setup.pdf) |
| 2 | [Serial datapath](schedule/day-02-dec-10-serial-datapath.pdf) |
| 3 | [Scoreboard and stalls](schedule/day-03-dec-11-scoreboard-and-stalls.pdf) |
| 4 | [PicoRV32 integration](schedule/day-04-dec-12-picorv32-integration.pdf) |
| 5 | [Parallel datapath](schedule/day-05-dec-13-parallel-datapath.pdf) |
| 6 | [Matrix multiply](schedule/day-06-dec-14-matrix-multiply.pdf) |
| 7 | [Scalar baseline](schedule/day-07-dec-15-scalar-baseline.pdf) |
| 8 | [Cycle benchmarks](schedule/day-08-dec-16-cycle-benchmarks.pdf) |
| 9 | [FPGA synthesis and timing](schedule/day-09-dec-17-fpga-synthesis-and-timing.pdf) |
| 10 | [Demo and portfolio](schedule/day-10-dec-18-demo-and-portfolio.pdf) |

The [verification archive](evidence/README.md) contains the simulator logs, test reports, VCD waveforms, and built firmware from the Windows workstation.

- [Day 1 setup and verification report](day-01-setup-and-verification.pdf)
- [Day 1 step-by-step walkthrough](day-01-step-by-step.pdf)
- [Verified Day 1 results and tool versions](day-01-results.txt)
- [Day 2 implementation and verification](day-02-implementation-and-verification.pdf)
- [Day 2 step-by-step walkthrough](day-02-step-by-step.pdf)
- [Verified Day 2 results](day-02-results.txt)
- [Day 2 waveform in VCD format](day-02-dot4.vcd)
- [Day 3 regression and verification](day-03-regression-and-verification.pdf)
- [Day 3 step-by-step walkthrough](day-03-step-by-step.pdf)
- [Verified Day 3 results](day-03-results.txt)
- [Day 3 regression waveform in VCD format](day-03-dot4-regression.vcd)
- [Day 4 integration and verification](day-04-integration-and-verification.pdf)
- [Day 4 step-by-step walkthrough](day-04-step-by-step.pdf)
- [Verified Day 4 results](day-04-results.txt)
- [Day 4 PCPI and memory waveform](day-04-pcpi.vcd)
- [Day 5 parallel datapath report](day-05-parallel-datapath-report.pdf)
- [Day 5 step-by-step walkthrough](day-05-step-by-step.pdf)
- [Verified Day 5 result and latency counts](day-05-results.txt)
- [Day 5 serial waveform](day-05-unit-serial.vcd) and [parallel waveform](day-05-unit-parallel.vcd)
- [Day 6 matrix multiply report](day-06-matrix-multiply-report.pdf)
- [Day 6 step-by-step walkthrough](day-06-step-by-step.pdf)
- [Verified Day 6 signed matrices and instruction encodings](day-06-results.txt)
- [Day 7 scalar baseline report](day-07-scalar-baseline-report.pdf)
- [Day 7 step-by-step walkthrough](day-07-step-by-step.pdf)
- [Day 7 accepted marker edges and results](day-07-results.txt)
- [Day 8 benchmark report](day-08-benchmark-report.pdf)
- [Day 8 step-by-step walkthrough](day-08-step-by-step.pdf)
- [Day 8 cycle and speedup CSV](day-08-cycles.csv)
- [Day 8 benchmark results and methodology](day-08-results.txt)
- [Day 9 FPGA resource and timing report](day-09-fpga-timing-report.pdf)
- [Day 9 step-by-step walkthrough](day-09-step-by-step.pdf)
- [Day 9 FPGA comparison CSV](day-09-fpga.csv)
- [Day 9 synthesis and route results](day-09-results.txt)

- [Day 10 closeout report](day-10-closeout-report.pdf)
- [Day 10 step-by-step walkthrough](day-10-step-by-step.pdf)
- [Day 10 demo script](demo.md)
- [Day 10 clean-run evidence](evidence/day10/README.md)

## Run on Linux

Use Python 3.10 or later, Verilator 5.036 or later, Bash, GNU Make, and a C++ compiler. Run these commands from the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make -C tests/smoke SIM=verilator
python dot4_reference.py
make -C tests/dot4 SIM=verilator
```

The DOT4 test writes its XML report and VCD trace under tests/dot4/.

Run the Day 3 suite with the same Makefile.

```bash
make -C tests/dot4 SIM=verilator COCOTB_TEST_MODULES=test_dot4_regression
```

For Day 4, put the RISC-V GNU assembler, linker, objcopy, and objdump on
PATH with the riscv64-unknown-elf- prefix or pass --tool-prefix to the
firmware builder.

```bash
python firmware/build_fw.py --output-dir tests/soc
make -C tests/soc SIM=verilator
```

The Day 5 comparison uses Verilator. Set mode to 0 for serial or 1 for
parallel and use the same commands for both values. The firmware built
above supplies the boot image for the SoC test.

```bash
mode=1
make -C tests/dot4 SIM=verilator PARALLEL="$mode" \
  COCOTB_TEST_MODULES=test_dot4_regression,test_latency
make -C tests/soc SIM=verilator PARALLEL="$mode"
```

The Python runner also supports a separate build directory.

```bash
python run_day01.py --sim verilator --build-dir build/day01
```

Run the Day 6 matrix fixtures with the same SoC Makefile and RISC-V cross-binutils.
Build one ROM per value of K and use that ROM for both modes.

```bash
for k in 5 8; do
  python firmware/build_fw.py --source firmware/matmul_dot4.S \
    --matrix-k "$k" --output-dir "build/day06/k$k"
  cp "build/day06/k$k/fw.hex" tests/soc/fw.hex
  for mode in 0 1; do
    DOT4_MATRIX_K="$k" make -C tests/soc SIM=verilator PARALLEL="$mode" \
      DOT4_TRACE=0 COCOTB_TEST_MODULES=test_matmul
  done
done
```

Run the Day 7 timing test with the fixed K=8 fixture. Build both kernels and
stage the same DOT4 ROM for its serial and parallel runs.

```bash
for kernel in scalar dot4; do
  python firmware/build_fw.py --source "firmware/matmul_$kernel.S" \
    --matrix-k 8 --output-dir "build/day07/$kernel"
done
for mode in scalar serial_dot4 parallel_dot4; do
  kernel=dot4
  parallel=0
  case "$mode" in
    scalar) kernel=scalar ;;
    parallel_dot4) parallel=1 ;;
  esac
  cp "build/day07/$kernel/fw.hex" tests/soc/fw.hex
  DOT4_TIMED_MODE="$mode" make -C tests/soc SIM=verilator PARALLEL="$parallel" \
    DOT4_TRACE=0 COCOTB_TEST_MODULES=test_matrix_timing
done
```

### Full Linux benchmark

From the project root in the installed Python environment, run the four
ROM builds and the twelve trials below. Use a clean source checkout so
the simulator compiles from an empty build directory.

```bash
set -e
mkdir -p logs
for k in 8 17; do
  for kernel in scalar dot4; do
    python firmware/build_fw.py --source "firmware/matmul_$kernel.S" \
      --matrix-k "$k" --output-dir "build/day08/k$k/$kernel"
  done
  for trial in 1 2; do
    for mode in scalar serial_dot4 parallel_dot4; do
      kernel=dot4
      parallel=0
      case "$mode" in
        scalar) kernel=scalar ;;
        parallel_dot4) parallel=1 ;;
      esac
      cp "build/day08/k$k/$kernel/fw.hex" tests/soc/fw.hex
      stem="logs/day08-k$k-r$trial-${mode//_/-}"
      rm -f tests/soc/results.xml
      DOT4_MATRIX_K="$k" DOT4_TIMED_MODE="$mode" \
        make -C tests/soc SIM=verilator PARALLEL="$parallel" \
        DOT4_TRACE=0 COCOTB_TEST_MODULES=test_matrix_timing > "$stem.log" 2>&1
      cp tests/soc/results.xml "$stem.xml"
    done
  done
done
python benchmark_cycles.py --logs logs --firmware build/day08 \
  --output build/day08/cycles.csv
```

The Windows closeout used the equivalent guest suite in
[day01_guest.sh](../tools/windows/day01_guest.sh).

## Rerun on the original Windows workstation

Open a regular PowerShell terminal in this folder and run:

```powershell
.\Run-Day01.ps1
.\Run-Day02.ps1
.\Run-Day03.ps1
.\Run-Day04.ps1
.\Run-Day05.ps1
.\Run-Day06.ps1
.\Run-Day07.ps1
.\Run-Day08.ps1
```

This uses the portable QEMU tools and Alpine guest under the original workspace's `work/` directory. The launcher stages the current source, runs the checks, saves local logs, and shuts the guest down. `-WorkspaceRoot` can point to that existing toolchain workspace if the repository is moved. To use the installed native Windows Icarus environment, run `.\Run-Day01.ps1 -Simulator Icarus`.

The Day 2 command exports logs/day02-verilator-dot4.log, logs/day02-results.xml, and logs/day02-dot4.vcd. Day 3 exports logs/day03-verilator-regression.log, logs/day03-results.xml, and logs/day03-dot4-regression.vcd. Run one guest session at a time.

Day 4 assembles the firmware with the workspace's Windows cross-binutils, leaves the binary, disassembly, and ROM image in build/day04/, and exports its log, XML, and PCPI capture to logs/.

Day 5 assembles one firmware image in build/day05/ and runs both standalone and SoC configurations in one guest session. The four sets of log, XML, and VCD files in logs/ use the names day05-unit-serial, day05-unit-parallel, day05-soc-serial, and day05-soc-parallel.

Day 6 builds the K=5 and K=8 ROMs in `build/day06/` and runs each image in both modes. The four logs and XML reports in `logs/` use stems `day06-k5-serial`, `day06-k5-parallel`, `day06-k8-serial`, and `day06-k8-parallel`. The checked-in [matrix fixtures](../tests/soc/matrix_fixtures.json) contain the inputs and signed golden outputs.

Day 7 builds the scalar and DOT4 K=8 ROMs in `build/day07/` and runs scalar, serial DOT4, and parallel DOT4 in one guest session. The three logs and XML reports in `logs/` use stems `day07-scalar`, `day07-serial-dot4`, and `day07-parallel-dot4`. Each passing log includes the accepted marker edges, their cycle difference, the result matrix, and the counts of data reads and arithmetic writebacks.

Day 8 runs two independent simulation trials per mode and depth. It exports the twelve log and XML pairs in `logs/` and writes the verified table to `build/day08/cycles.csv`. Both DOT4 modes use the same ROM at each depth. The K=8 case uses the existing fixed fixture. The K=17 case uses the checked-in seed 1708 fixture with a one-lane tail.

Rebuild the CSV from the archived evidence with Python on Windows or Linux.

```text
python benchmark_cycles.py --logs docs/evidence/day08 --firmware docs/evidence/day08/firmware --output build/day08/archive-check.csv
```

## Run the Day 9 FPGA flow

On the original Windows workstation, the prepared environment is under
`work/dot4-day09-tools/venv` in the workspace. Run the launcher from the project root.

```powershell
.\Run-Day09.ps1
```

To prepare a separate environment for Day 9, use 64-bit Python and the pinned
package list. Set `$ws` to the workspace containing the `work/` directory.

```powershell
$ws = (Resolve-Path ..\..).Path
$fpgaVenv = Join-Path $ws 'work\dot4-day09-tools\venv'
python -m venv $fpgaVenv
$fpgaPython = Join-Path $fpgaVenv 'Scripts\python.exe'
& $fpgaPython -m pip install --only-binary=:all: -r requirements-fpga.txt
.\Run-Day09.ps1 -WorkspaceRoot $ws
```

On Linux, use the pinned YoWASP tools in an active Python environment or specify
the native tool names as shown below. The runner uses the same target, clock
constraint, and seed for both modes.

```bash
python run_day09.py --yosys yosys --nextpnr nextpnr-ecp5
```

The default output is `build/day09/`. It contains `comparison.csv`,
`settings.json`, tool versions, and each mode's synthesis and route outputs.
The timing top samples the DOT4 unit's pins at both register boundaries.
Route reports use automatically assigned pins and describe this standalone block.

## Files

| Location | Purpose |
| --- | --- |
| `tests/smoke/` | SystemVerilog register, cocotb test, and Verilator Makefile |
| `rtl/dot4.sv` | Serial and parallel DOT4 datapaths with shared ready/valid control |
| `tests/dot4/` | Directed tests, the scoreboard regression, and the unit latency test |
| `rtl/dot4_pcpi.sv` and `rtl/dot4_soc.sv` | PicoRV32 coprocessor bridge, boot ROM, RAM, and marker decode |
| `rtl/vendor/` | Commit-pinned upstream PicoRV32 source and license |
| `firmware/` and `tests/soc/` | Bare-metal smoke program, ROM builder, and CPU integration test |
| `firmware/matmul_dot4.S` and `tests/soc/test_matmul.py` | 4-by-4 RV32 matrix kernel and transaction scoreboard |
| `firmware/matmul_scalar.S` and `tests/soc/test_matrix_timing.py` | Scalar RV32M kernel and marker-to-marker timing test |
| `benchmark_cycles.py` | Validates the twelve Day 8 trials and writes the cycle and speedup CSV |
| `rtl/dot4_timing.sv` and `run_day09.py` | Registered timing top and controlled ECP5 synthesis and routing flow |
| `dot4_reference.py` | Signed dot product, byte packing, and matrix reference |
| `tools/windows/` | Scripts that stage and run the workspace-local Linux guest |
| `docs/` | Reports, walkthroughs, verification records, and captured DOT4 traces |
| `logs/` | Raw logs from local reruns, ignored by Git |

Tool binaries, package caches, virtual environments, and guest disk images live in the toolchain workspace.
