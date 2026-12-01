# Four-lane SIMT core

This single-warp SystemVerilog core executes a shared 16-bit instruction
stream across four independent 32-bit register banks. An effective mask
selects which lanes write registers or access memory. A single data port
serializes the selected lane accesses.

The vector-add demo checks seeded lengths **1, 3, 4, 5, and 17** against
Python, including overflow, guard words, stalls, and reset recovery.
The 17-element case uses five dispatches. Its final group writes one
word, at `0x3040`, with effective mask `0x1`.

[Two-minute demo and resume bullet](demo.md) ·
[Reproduce the full SIMT demo](#reproduce-the-full-simt-demo)

## Architecture

```mermaid
flowchart LR
    Host["Dispatch<br/>group base, A/B/C bases, dispatch mask"] --> Ctrl["Shared PC and instruction decode"]
    Ctrl -->|"word PC"| ROM["16-bit instruction ROM"]
    ROM -->|"instruction word"| Ctrl
    Ctrl --> Mask["Effective mask<br/>dispatch AND program mask"]
    Ctrl -->|"decoded operation"| Lanes["Four lane register banks<br/>8 × 32-bit registers per lane"]
    Mask -->|"lane enables"| Lanes
    Mask -->|"select pending lanes"| Mem["Serialized data port<br/>one outstanding read"]
    Lanes -->|"address and store data"| Mem
    Mem -->|"read response"| Lanes
    AB["A and B input words"] -->|"read data"| Mem
    Mem -->|"accepted stores"| C["C output words<br/>guard words preserved"]
```

## Verified vector-add results

These are Icarus Verilog **simulation cycles**, summed from accepted start
to HALT for each dispatch. The baseline stub accepts requests when idle
and presents each read response on the next edge. Both test block controls
are low.

| Vector length | Groups | Final mask | Simulated cycles | Reads | Stores |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 1 | 0x1 | 10 | 2 | 1 |
| 3 | 1 | 0x7 | 20 | 6 | 3 |
| 4 | 1 | 0xf | 25 | 8 | 4 |
| 5 | 2 | 0x1 | 35 | 10 | 5 |
| 17 | 5 | 0x1 | 110 | 34 | 17 |

[Cycle CSV](../docs/evidence/day21/cycles.csv) ·
[Length-17 waveform](../docs/evidence/day20/length-17-tail.png) ·
[Raw accepted tail events](../docs/evidence/day20/length-17-tail.log) ·
[Python oracle](reference.py) · [Python checks](tests/test_reference.py) and [vector checks](tests/test_vector_add.py)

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
versions, and generated tables are under `build/simt/demo/`. It returns an error status if a stage or CSV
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

## Two-warp simulation

An extension adds two independent four-lane contexts and a shared
round-robin data port. Run `python -B -m simt.run_two_warp` with Icarus
on PATH, or pass the same Windows `--tool-dir` as in the baseline demo.
[Design and model](two-warp-contract.md) ·
[RTL verification, waveform, and run commands](../docs/evidence/day26/README.md)
