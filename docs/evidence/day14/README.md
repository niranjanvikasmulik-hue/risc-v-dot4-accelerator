# Day 14 masked ADD RTL

The arithmetic RTL uses the same fixed-width instructions as the model.
The testbench loads a small ROM, preloads lane registers after start, and
emits the PC, instruction word, effective mask, and lane writes at each
execution edge. One nanosecond later it emits the control state and all
32 lane registers. The Python runner compares each snapshot and reports
a mismatch with the case, PC, mask, and register index.

## Rerun

With Icarus Verilog available on PATH, run this from the repository root.

```powershell
python -B -m simt.run_rtl
```

On the original Windows workstation, the current tools are under
`work/gpu-tools/ucrt64/bin` in the workspace. Run this from the original
project location to use those executables directly.

```powershell
$ws = (Resolve-Path ../..).Path
$toolsDir = Join-Path $ws 'work/gpu-tools/ucrt64/bin'
python -B -m simt.run_rtl --tool-dir $toolsDir
```

The runner writes `build/simt/day14/` by default. It compiles with
`iverilog -g2012 -Wall -s simt_tb`, runs all cases with `vvp`, and
reruns the sparse case with `+CASE=1 +VCD`. Each case has an eight-edge
simulation limit. The test data and compiled image are generated locally.

## Evidence

Eight RTL trials and seventeen instruction-edge snapshots matched Python
with Icarus 13.0. A fresh output directory reproduced the result and all
VCD events. At 35 ns SETMASK changes the program mask. At 45 ns the ADD
edge sees PC 1, mask 0x5, and lane write enables 0x5. HALT asserts done
at 55 ns. The final r3 values are [11, 99, 33, 99].

- [RTL and Python comparison summary](rtl-results.txt)
- [Instruction snapshots](instruction-snapshots.txt)
- [Waveform check](waveform-check.txt), [annotated waveform](sparse-annotated.png), and [raw VCD](masked-add.vcd)
- [RTL source](../../../simt/rtl/simt_core.sv) and [testbench](../../../simt/tests/simt_tb.sv)
- [Report](../../day-14-rtl-report.pdf) and [step-by-step guide](../../day-14-step-by-step.pdf)
