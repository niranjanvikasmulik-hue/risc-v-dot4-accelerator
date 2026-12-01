# Day 22 clean SIMT reproduction

## Run one command

From the repository root with Python and Icarus Verilog on PATH:

```powershell
python -B -m simt.run_demo
```

On the original Windows workstation, the portable tool path works from
a fresh source extraction at any location:

```powershell
$sim = Join-Path $env:USERPROFILE 'Documents/Codex/2026-11-26/ho/work/gpu-tools/ucrt64/bin'
python -B -m simt.run_demo --tool-dir $sim
```

The launcher creates build/simt/demo and uses the existing runners to copy
the tracked ROM and generate fixtures. It runs the ISA check, Python unit
tests, arithmetic RTL, directed memory, vector add, stall and reset checks,
seeded lengths, and cycle metrics. It compares three generated CSVs to the
tracked evidence and returns a nonzero status on failure. No pip installs
are needed for these simulation checks.

## Clean validation

The documented Windows command ran in an extracted source tree at a path
with spaces. The extraction began without build or logs directories. It
regenerated eight passing checks, the tail VCD, and the three matching CSVs.

The first attempt found a line-ending mismatch. Git's Windows settings
had converted the tracked CSV to CRLF, while the generator emits LF.
The launcher now reads both as text with universal newlines and still
requires exact CSV text after normalization. A deliberate change from
10 to 11 in an isolated reference copy returned exit code 1.

| Build file | Tracked reference |
| --- | --- |
| scale/results.csv | [Day 20 vector-length counts](../day20/results.csv) |
| metrics/cycles.csv | [Day 21 case totals](../day21/cycles.csv) |
| metrics/groups.csv | [Day 21 group data](../day21/groups.csv) |

- [Clean-run log](clean-run.txt) and [runtime versions](dependencies.txt)
- [Reproduction notes and generated file digests](clean-validation.txt)
- [Deliberate mismatch and exit status](negative-check.txt)
- [Launcher source](../../../simt/run_demo.py)
- [Day 22 report](../../day-22-clean-run-report.pdf) and [step-by-step guide](../../day-22-step-by-step.pdf)
