# Day 15 masked memory path

The core now executes LD_A, LD_B, and ST_C through a shared 32-bit memory
port. An accepted dispatch latches the group index and byte bases. Each
memory instruction snapshots the effective mask into pending bits.
The lowest pending bit selects the next lane.

| State | Request and response behavior | How the lane completes |
| --- | --- | --- |
| EXECUTE | Decode the current ROM word and capture the selected base, register, and mask. | A zero mask retires immediately without bus traffic. |
| ISSUE | Hold valid, address, write flag, and write data until ready. | A store commits at request acceptance. A read moves to READ_RESPONSE. |
| READ_RESPONSE | Assert response ready and keep the current lane selected. | The response handshake writes the destination register and clears the pending lane. |

The PC waits until the final enabled lane completes. Reset clears the
core's pending state and the stub's unanswered read. C words already
written remain in memory. The testbench changes the external dispatch
inputs after start to exercise the held configuration.

## Run

From the original repository location in Windows PowerShell:

```powershell
$ws = (Resolve-Path ../..).Path
$sim = Join-Path $ws 'work/gpu-tools/ucrt64/bin'
python -B -m simt.run_memory --tool-dir $sim
python -B -m simt.run_rtl --tool-dir $sim
```

Alternatively, omit the tool-dir argument when Icarus is on PATH.
The memory runner generates the ROM and fixture under build/simt/day15.
The memory stub rejects unaligned or out-of-range requests. The trace
checker pairs each accepted read with a later response at the same PC,
and requires a memory instruction to retire at its final transfer.

## Accepted events

The masked-copy program is LD_A r1, ST_C r1, HALT. Mask 0x5 loads A at
0x1000 and 0x1008, then stores 11 and 33 at C addresses 0x3000 and 0x3008.
C lanes 1 and 3 keep 99. Mask zero retires the same instructions with
no requests and all eight C words still 99.

- [Masked-copy edges](masked-copy.log) and [zero-mask edges](zero-mask-copy.log)
- [Memory results](memory-results.txt) and [arithmetic regression](arithmetic-regression.txt)
- [RTL](../../../simt/rtl/simt_core.sv), [memory stub](../../../simt/tests/memory_stub.sv), and [testbench](../../../simt/tests/memory_tb.sv)
- [Memory path report](../../day-15-memory-report.pdf) and [step-by-step guide](../../day-15-step-by-step.pdf)
