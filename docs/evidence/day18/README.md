# Day 18 reset-and-repeat simulation

The December 10 worksheet provides a simulation route while the board
details are pending. I exercised both manual-start DOT4 settings twice,
cleared the stored verdict between runs, and tested the serial four-pin top
for one automatic start per reset. The [board checklist](../../dot4-board-bring-up.md)
records the details needed for a hardware run.

| Run | Manual start | Serial responses | Parallel responses | Board auto-start |
| --- | ---: | --- | --- | ---: |
| 1 | 35 ns | 95 ns = 65,536, 155 ns = 7,620 | 75 ns = 65,536, 115 ns = 7,620 | 55 ns |
| 2 | 265 ns | 325 ns = 65,536, 385 ns = 7,620 | 305 ns = 65,536, 345 ns = 7,620 | 285 ns |

These are testbench timestamps. PASS rose at each second response
handshake. On the 245 ns reset edge the earlier PASS cleared. I checked
the event sequence against the raw Icarus VCD and repeated the three
Day 16 SIMT vector tests as a regression.

## Rerun

From the original repository location in Windows PowerShell:

```powershell
$ws = (Resolve-Path ../..).Path
$sim = Join-Path $ws 'work/gpu-tools/ucrt64/bin'
python -B -m run_selftest_repeat --tool-dir $sim
python -B -m simt.run_vector_add --tool-dir $sim
```

Omit tool-dir when Icarus is on PATH. The repeat runner generates
build/selftest/day18/selftest-repeat.vcd. The pre-edge samples determine
the accepted ready/valid transfers. The DONE log samples status one
nanosecond after the corresponding rising edge.

- [Repeat event log](repeat-results.txt) and [SIMT regression](simt-regression.txt)
- [Annotated first serial run](selftest-annotated.png), [raw two-run VCD](selftest-repeat.vcd), and [verified edges](waveform-check.txt)
- [Repeat testbench](../../../tests/selftest/test_selftest_repeat.sv)
- [Day 18 report](../../day-18-repeat-report.pdf) and [step-by-step guide](../../day-18-step-by-step.pdf)
