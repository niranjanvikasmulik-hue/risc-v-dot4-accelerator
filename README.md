# RISC-V DOT4 accelerator

A custom DOT4 instruction attached to an RV32 PicoRV32 core through PCPI.
Each instruction multiplies four pairs of signed INT8 lanes, masks inactive
lanes, and writes back a signed 32-bit sum. The serial variant reuses one
multiplier. The parallel variant registers four products and reduces them
in the next stage. Bare-metal firmware uses both to multiply INT8 matrices.

## Datapath

```mermaid
flowchart LR
    FW["RV32 matrix firmware"] --> CPU["Upstream PicoRV32"]
    CPU -->|"PCPI instruction and packed operands"| DEC["DOT4 decode and lane mask"]
    DEC --> SER["Serial: one DSP, four lane steps"]
    DEC --> PAR["Parallel: four DSPs, registered reduction"]
    SER --> RET["Signed 32-bit result"]
    PAR --> RET
    RET -->|"PCPI writeback"| CPU
    CPU -->|"C stores and timing markers"| MEM["Simulated RAM and marker decode"]
```

PicoRV32 is the upstream CPU. Project RTL covers the custom instruction and
PCPI bridge, both DOT4 datapaths, and the integration harness. The project
also includes the assembly kernels, Python reference, and self-checking tests.
See the [pinned CPU source and license](rtl/vendor/README.md).

## Run the demo

On the original Windows workstation, open PowerShell in a clean checkout
and point the launchers at the prepared toolchain workspace. Run one guest
at a time. Set `$ws` to the folder containing `work/dot4-toolchain/` and
`work/dot4-day09-tools/`.

```powershell
$ws = Read-Host 'Workspace folder containing work'
.\Run-Day05.ps1 -WorkspaceRoot $ws
.\Run-Day08.ps1 -WorkspaceRoot $ws
.\Run-Day09.ps1 -WorkspaceRoot $ws
Import-Csv build/day08/cycles.csv | Format-Table
Import-Csv build/day09/comparison.csv | Format-Table
```

The clean run used Verilator 5.042, cocotb 2.0.1, Python 3.12.16 in Alpine
3.23.4, and the workspace RISC-V GNU binutils. The FPGA run used Yosys 0.71
and nextpnr-ecp5 0.11.1. See [Linux and Windows setup and reruns](docs/sprint.md)
and the [portable evidence check](docs/evidence/day10/README.md).

## What passed

- Both datapaths passed all 16 masks, signed extremes, 16 seeded inputs,
  a stalled response, and in-flight reset. Ready-response unit latency is
  4 cycles for serial and 2 for parallel.
- The PicoRV32 smoke firmware stored 65,536 in both modes. All twelve timed
  matrix trials matched all 16 signed outputs and the expected transaction
  counts on the scalar, serial DOT4, and parallel DOT4 paths.
- In the [held-response waveform](docs/evidence/day10/held-response.png),
  parallel DOT4 holds 16,386 for three stalled rising edges while the next
  request waits. The [raw trace](docs/evidence/day10/parallel-stall.vcd)
  is included.

## Results

Simulated job cycles for M=N=4 use accepted start and done marker stores.
Speedup divides scalar job cycles by the corresponding DOT4 job cycles.

| K | Scalar RV32M | Serial DOT4 | Parallel DOT4 | Parallel vs scalar |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 3,407 | 1,679 | 1,615 | 2.11x |
| 17 | 6,591 | 3,183 | 3,023 | 2.18x |

[Clean-run cycle CSV](docs/day-10-cycles.csv) · [Input fixtures and expected matrices](tests/soc/matrix_fixtures.json)

The following nextpnr estimates apply to the standalone registered DOT4
block on ECP5 LFE5U-25F, CABGA256, speed grade 6, using seed 42 and
automatically assigned pins. Both implementations meet the 50 MHz constraint.

| Mode | LUT4s | Flip-flops | DSPs | Routed Fmax | Critical path |
| --- | ---: | ---: | ---: | ---: | ---: |
| Serial | 122 | 200 | 1 | 77.30 MHz | 12.94 ns |
| Parallel | 157 | 245 | 4 | 134.25 MHz | 7.45 ns |

[Clean-run FPGA CSV](docs/day-10-fpga.csv) · [Netlists, timing paths, and tool logs](docs/evidence/day09/)

## SIMT sprint follow-on

[Start with the four-lane SIMT demo](simt/README.md) for the architecture,
one-command run, measured cycle counts, and the [two-minute script](simt/demo.md).

[Day 11 baseline review](docs/evidence/day11/README.md) tracks one K=17
result through the fixture, firmware, and RTL before the SIMT design work.
It includes the [implementation report](docs/day-11-baseline-report.pdf)
and [step-by-step guide](docs/day-11-step-by-step.pdf).

[Day 12 four-lane SIMT design](simt/README.md) defines the instruction,
dispatch, and memory contracts and gives a worked vector-add trace. See
the [design report](docs/day-12-design-report.pdf) and
[step-by-step guide](docs/day-12-step-by-step.pdf).

The [Day 13 reference model](docs/evidence/day13/README.md) and
[Day 14 masked-ADD RTL](docs/evidence/day14/README.md) now agree on the
arithmetic cases. The [SIMT run commands](simt/README.md#run-the-individual-checks)
reproduce the Python tests and the sparse-mask waveform.

[Day 15 adds masked loads and stores](docs/evidence/day15/README.md).
[Day 16 runs vector add through ROM, arithmetic, and memory](docs/evidence/day16/README.md),
including a guarded one-lane tail.

[Day 17 adds the DOT4 board self-test](docs/evidence/day17/README.md).
[Day 18 verifies reset and repeat in simulation](docs/evidence/day18/README.md).
The [board checklist](docs/dot4-board-bring-up.md) lists the inputs for hardware bring-up.

[Day 19 verifies stalls and reset recovery](docs/evidence/day19/README.md).
[Day 20 checks five seeded vector lengths](docs/evidence/day20/README.md)
and records the single accepted tail store at length 17.

[Day 21 measures SIMT cycles and lane activity](docs/evidence/day21/README.md).
[Day 22 runs the full SIMT regression with one documented command](simt/README.md#reproduce-the-full-simt-demo)
and verifies the [clean-run evidence](docs/evidence/day22/README.md).

[Day 23 packages the reviewer demo](docs/evidence/day23/README.md).
[Day 24 closes the SIMT simulation sprint](docs/evidence/day24/README.md)
with a clean acceptance run, decoded tail waveform, and follow-up experiments.

## Project files

- [Two-minute demo and resume bullets](docs/demo.md)
- [Day 10 closeout report](docs/day-10-closeout-report.pdf) and [reproduction guide](docs/day-10-step-by-step.pdf)
- [Day 1–10 schedule and detailed rerun instructions](docs/sprint.md)
- [Verification archive](docs/evidence/README.md)
