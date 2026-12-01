# Day 20 seeded SIMT vector-length regression

I extended the simulation bench and memory stub to 20 words for this run.
The eight-word default remains available for Day 15 and Day 16 tests.
The core RTL and existing five-word vector-add ROM are reused.

| Length | Dispatches | Final mask | Reads | Stores |
| ---: | ---: | --- | ---: | ---: |
| 1 | 1 | 0x1 | 2 | 1 |
| 3 | 1 | 0x7 | 6 | 3 |
| 4 | 1 | 0xf | 8 | 4 |
| 5 | 2 | 0x1 | 10 | 5 |
| 17 | 5 | 0x1 | 34 | 17 |

The base seed is **20261214**. Each case uses base seed XOR length.
The fixtures include explicit 32-bit wrap and signed boundary pairs.
The memory stub rejects any access outside the active input and output
ranges. Python compares every returned C bit pattern and all sentinel
words. The RTL checker compares each address, operation, and word with
the reference transfer sequence.

From the original repository location in Windows PowerShell:

```powershell
$ws = (Resolve-Path ../..).Path
$sim = Join-Path $ws 'work/gpu-tools/ucrt64/bin'
python -B -m simt.run_vector_scale --tool-dir $sim
Import-Csv build/simt/day20/results.csv | Format-Table
```

Omit tool-dir if Icarus is on PATH. The run used Icarus Verilog 13.0.
Use --length 5 --output build/simt/day20-debug to troubleshoot the shorter
tail without overwriting the full run. If a comparison fails, read
failure.txt in the case directory to find the seed and the first
mismatched C or bus word. The runner also keeps the generated fixture and
bus log there.

## Evidence

- [Comparison table](results.csv) and [complete passing transfer summary](transfers.txt)
- [Generated fixtures](fixtures/) and [fixed-seed runner](../../../simt/run_vector_scale.py)
- [Tail edge log](length-17-tail.log), [raw tail VCD](length-17-tail.vcd), and [annotated waveform](length-17-tail.png)
- [VCD cross-check](tail-check.txt) and [deliberate diagnostic test](failure-diagnostic.txt)
- [Day 20 report](../../day-20-vector-scale-report.pdf) and [step-by-step guide](../../day-20-step-by-step.pdf)

The fifth dispatch at group base 16 uses mask 0x1. It reads 0x1040 and
0x2040 and writes only 0xb0f2870b at 0x3040. The next three C slots keep 99.
A fresh repeat matched every fixture, the result CSV, the accepted transfer
summary, and the VCD events.
