# Day 19 memory stall and reset verification

The directed bench runs LD_A r1, ST_C r1, HALT with a one-lane dispatch.
The memory stub can independently block request readiness and read-response
presentation. These controls are tied low in the baseline vector bench.

| Check | Verified behavior |
| --- | --- |
| Request stall | Read address 0x1000 and store address/data 0x3000/11 held for three ready-low edges each. |
| Delayed response | PC and lane 0 r1 stayed unchanged for three extra edges. The accepted read response wrote r1 once and advanced PC from 0 to 1. |
| Store | One accepted write committed C[0] = 11 and advanced PC from 1 to 2. |
| Reset | An unanswered read containing 77 was discarded. The earlier C[0] = 11 remained in memory. |
| Restart | The same ROM, with fresh A[0] = 42, completed and wrote 42. |
| Zero mask | No requests or register writes. Control still reached HALT at word PC 2. |

Reset is synchronous and shared by the core and memory stub. The core
clears PC, masks, registers, and pending control. The stub clears its
pending response but retains memory contents. Request or response acceptance
uses a rising edge with both valid and ready high. Trace rows with sampled
timestamps are taken 1 ns after the corresponding rising edge.

From the original repository location in Windows PowerShell:

```powershell
$ws = (Resolve-Path ../..).Path
$sim = Join-Path $ws 'work/gpu-tools/ucrt64/bin'
python -B -m simt.run_memory_stalls --tool-dir $sim
```

Omit tool-dir when Icarus Verilog and vvp are on PATH. The runner saves
build/simt/day19/stalls.log and stops on failure.

- [Directed trace](stall-reset-results.txt)
- [Directed bench](../../../simt/tests/test_memory_stalls.sv) and [memory stub](../../../simt/tests/memory_stub.sv)
- [Day 19 report](../../day-19-stall-reset-report.pdf)
- [Day 19 step-by-step guide](../../day-19-step-by-step.pdf)
