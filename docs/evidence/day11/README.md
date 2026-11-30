# Day 11 DOT4 baseline review

Day 11 is the December 1 session in the four-lane SIMT schedule. It
establishes the existing DOT4 result before the SIMT design work begins.

## Three-line review

- **Mask.** K=17 has four full groups and a one-lane tail. Mask 0x1 lets the first tail lane add 7,620 and excludes three padding products worth 29,403.
- **Result.** The first four DOT4 groups sum to -5,969. Adding 7,620 gives signed C[0,0] = 1,651, which the matrix test sees stored at 0x10000200.
- **Timing and stall.** The K=17 parallel job takes 3,043 - 20 = 3,023 simulated cycles between accepted marker writes. In a separate unit trace, a response of 16,386 holds at three ready-low rising edges and transfers at 1460.001 ns.

## Reproduce the checks

From the repository root in PowerShell, run the existing collector against
the Day 10 log/XML pairs and ROMs, then run the Day 11 trace audit.

```powershell
$e = 'docs/evidence/day10'
$out = 'build/day10/practice-cycles.csv'
python benchmark_cycles.py --logs $e --firmware "$e/firmware" --output $out
python -B -m docs.evidence.day11.trace_k17
```

The collector matches all twelve logged matrices, checks the ROM hashes,
XML status and transaction counts, and compares each pair of trial edges.
The audit runs the Python reference over all five groups for C[0,0], checks
the tail instruction at byte PC 0x54, cross-checks the passing parallel
log, and samples the raw Verilator VCD. The three hold edges are
1430.001 ns, 1440.001 ns and 1450.001 ns. The earlier waveform annotation
labels the times to the nearest integer ns.

## Independent simulator repeat

I extracted the tracked Day 10 files into a new folder and ran
Run-Day08.ps1 against the original workspace's prepared Alpine QEMU guest.
The four freshly assembled ROM images matched the Day 10 images, and the
result CSV matched byte for byte. The fresh trial log/XML pairs and version
record are under [fresh/](fresh/).

To run the collector against the fresh Day 11 logs on a machine with Python,
use the already verified Day 10 ROM copies.

```powershell
python benchmark_cycles.py --logs docs/evidence/day11/fresh `
    --firmware docs/evidence/day10/firmware `
    --output build/day11/fresh-check.csv
```

## Files

- [Rebuilt benchmark CSV](../../day-11-cycles.csv) and [run summary](run-summary.txt)
- [K=17 audit output](trace-k17.txt) and [the Python audit](trace_k17.py)
- [Original K=17 parallel trial](../day10/day08-k17-r1-parallel-dot4.log) and [input fixture](../../../tests/soc/matrix_fixtures.json)
- [Annotated unit waveform](../day10/held-response.png) and [raw unit trace](../day10/parallel-stall.vcd)
