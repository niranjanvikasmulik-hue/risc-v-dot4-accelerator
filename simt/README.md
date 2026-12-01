# Four-lane SIMT core

Day 12 defines the simulator-first core for one warp of four lanes. A shared
instruction stream operates on independent 32-bit register values in lanes
0 through 3. The first kernel computes five vector additions in two
dispatches and leaves the three inactive output slots untouched.

```mermaid
flowchart LR
    Host["Dispatch: group base, mask, A/B/C bases"] --> Ctrl["Shared PC, decode and mask control"]
    Ctrl -->|"16-bit word address"| ROM["Instruction ROM"]
    ROM -->|"instruction word"| Ctrl
    Ctrl --> Lanes["4 lanes × 8 registers × 32 bits"]
    Lanes -->|"one enabled lane at a time"| Mem["Single 32-bit data memory port"]
    Mem -->|"read writeback"| Lanes
```

## Execution contract

- **Dispatch.** On an idle start handshake, latch the dispatch mask, group
  base, and three byte addresses. Clear lane registers, start at word PC 0,
  and initialize the program mask to `0xf`.
- **Mask.** The effective mask is the dispatch mask AND the program mask.
  Bit `i` controls lane `i`. `SETMASK` changes the program mask only.
  An inactive lane keeps its registers and generates zero memory requests.
- **Address.** Each selected lane uses `base + 4 * (group_base + lane_id)`.
  The host supplies aligned bases and in-range addresses. Lane data and
  arithmetic results use 32-bit bit patterns.
- **Execution.** `ADD` wraps modulo 2^32. `LD_A`, `LD_B`, and `ST_C`
  visit enabled lanes in ascending order through one port. The PC waits
  until the final access finishes. A zero-mask instruction still retires.
- **Control.** `HALT` holds its own PC and asserts completion. An illegal
  word terminates with a fault. Synchronous reset has priority and clears
  pending state. Reset of the memory stub cancels unanswered reads.

## First program

| Word PC | Encoding | Operation |
| ---: | --- | --- |
| 0 | `3200` | `LD_A r1` |
| 1 | `4400` | `LD_B r2` |
| 2 | `1650` | `ADD r3, r1, r2` |
| 3 | `5600` | `ST_C r3` |
| 4 | `f000` | `HALT` |

Dispatch group base 0 with mask `0xf` and group base 4 with mask `0x1`.
With inputs `[1,2,3,4,5]` and `[10,20,30,40,50]`, the destination
contains `[11,22,33,44,55,99,99,99]` when guards start at 99.
The hand trace gives every active load and store address.

[ISA and interface contract](isa.md) · [Hand trace](examples/vector_add_trace.md) ·
[ROM image](examples/vector_add.hex) · [Day 12 verification](../docs/evidence/day12/README.md)

## Reproduce the full SIMT demo

From the repository root with Python and Icarus (`iverilog` and `vvp`) on PATH:

```powershell
python -B -m simt.run_demo
```

On the original Windows workstation, use the portable Icarus directory below.
The explicit tool path works in a clean source copy at a different location.

```powershell
$sim = Join-Path $env:USERPROFILE 'Documents/Codex/2026-11-26/ho/work/gpu-tools/ucrt64/bin'
python -B -m simt.run_demo --tool-dir $sim
```

The launcher generates ROM and fixture copies, runs eight checks, and compares
three CSVs with the tracked evidence after normalizing line endings. Logs,
versions, and generated tables
are under `build/simt/demo/`. It returns an error status if a stage or CSV
check fails. Python dependencies are all in the standard library.

[Detailed clean-run evidence](../docs/evidence/day22/README.md)

## Run the individual checks

Day 13 provides an instruction-level Python reference. Day 14 provides
clocked SystemVerilog for ADD, SETMASK, and HALT. Days 15 and 16 add the
shared memory port and a complete vector-add kernel. Run the commands below
from the repository root with Python 3.10 or newer and Icarus on PATH.

```powershell
python -B -m unittest -v simt.tests.test_reference simt.tests.test_vector_add
python -B -m simt.tests.test_reference
python -B -m simt.run_rtl
python -B -m simt.run_memory
python -B -m simt.run_vector_add
python -B -m simt.run_memory_stalls
python -B -m simt.run_vector_scale
python -B -m simt.run_vector_metrics
```

The RTL runner compares all thirty-two lane registers and shared control
at every instruction edge. Its output includes a short VCD for the
sparse mask. Use the Day 14 notes to point at the portable Windows tools.

[Day 13 Python evidence](../docs/evidence/day13/README.md) ·
[Day 14 RTL evidence and Windows commands](../docs/evidence/day14/README.md)

[Day 15 memory checks](../docs/evidence/day15/README.md) ·
[Day 16 vector-add checks](../docs/evidence/day16/README.md)

[Day 19 stall and reset checks](../docs/evidence/day19/README.md) ·
[Day 20 seeded vector-length checks](../docs/evidence/day20/README.md)

[Day 21 cycle and lane metrics](../docs/evidence/day21/README.md)
