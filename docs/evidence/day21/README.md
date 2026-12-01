# Day 21 SIMT cycle and lane measurements

## Counting rules

- Start is the rising edge with start_valid and start_ready both high.
- HALT is the rising edge whose settled state asserts done. The bench
  checks the post-edge state after 1 ns and retains the rising-edge index.
- Group cycles are HALT edge index minus start edge index. Totals add
  elapsed cycles across groups. Host dispatch gaps and reset are outside
  the interval. The bench clock period is 10 ns.
- Retired counts the five valid instructions, including HALT. Lane ADDs
  count set bits in the actual lane write-enable at ADD retirement.
  Reads and stores count accepted bus requests, with reads paired to
  their responses by the memory checker.
- Baseline stub request ready is high whenever it has no outstanding
  read. A read response can transfer on the edge after its request.
  The request and response block inputs are both low.

For m active lanes the independent prediction is two loads at 1 + 2m
cycles each, one cycle for ADD, 1 + m for ST_C, and one cycle for HALT.
That gives 5 + 5m elapsed cycles per group, five retired instructions,
m lane ADDs, 2m reads, and m stores. The measured and expected columns
are reported separately in both CSVs.

## Run

From the original repository location in Windows PowerShell:

```powershell
$ws = (Resolve-Path ../..).Path
$sim = Join-Path $ws 'work/gpu-tools/ucrt64/bin'
python -B -m simt.run_vector_metrics --tool-dir $sim
Import-Csv build/simt/day21/cycles.csv | Format-Table
```

Omit tool-dir when Icarus is on PATH. Use a distinct --output directory
for a clean repeat. Both captured runs used Icarus Verilog 13.0 and Python
3.11.9. The five lengths use the Day 20 fixtures and base seed 20261214.

- [Case totals and predictions](cycles.csv)
- [Per-group metrics and edge indices](groups.csv)
- [Filtered measurement and transfer trace](edge-trace.txt)
- [Measurement report](../../day-21-metrics-report.pdf) and [step-by-step guide](../../day-21-step-by-step.pdf)
