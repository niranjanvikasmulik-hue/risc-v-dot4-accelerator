# Day 17 DOT4 self-test

A manual-start sequencer instantiates the existing DOT4 block. It holds
request valid until acceptance, waits for the response handshake, compares
the value, and issues the tail only after the first result retires.
The verdict is sticky until reset.

| Vector | A | B | Mask | Expected |
| --- | --- | --- | --- | ---: |
| Full | 0x80808080 | 0x80808080 | 0xf | 65,536 |
| Tail | 0x63636381 | 0x636363c4 | 0x1 | 7,620 |

The timeout budget is per vector and covers both request and response wait.
An accepted response on the final allowed edge still gets compared.
The four-pin board top synchronizes reset release and issues one start.

## Verify it

From the original repository location in Windows PowerShell:

```powershell
$ws = (Resolve-Path ../..).Path
$sim = Join-Path $ws 'work/gpu-tools/ucrt64/bin'
python -B -m run_selftest --tool-dir $sim
```

Omit tool-dir when Icarus is on PATH. The two positive cases passed in
Icarus 13.0. A parallel run deliberately expected 7,621 and asserted FAIL
on the actual 7,620 result. A serial run with a two-edge budget asserted
FAIL after one accepted request and zero responses. The bench tries a
second start after the verdict and checks that the state remains sticky.
An independent repeat produced the same event log.

- [Verified simulation events](selftest-results.txt)
- [ECP5 synthesis check](synthesis-summary.txt) and [board bring-up checklist](../../dot4-board-bring-up.md)
- [Self-test RTL](../../../rtl/dot4_selftest.sv) and [four-pin top](../../../rtl/dot4_board_top.sv)
- [Day 17 report](../../day-17-selftest-report.pdf) and [step-by-step guide](../../day-17-step-by-step.pdf)
