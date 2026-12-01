# Day 12 design checks

The December 2 worksheet defines a first single-warp SIMT core. The
[one-page spec](../../../simt/README.md) and [ISA contract](../../../simt/isa.md)
record the choices for the next model and RTL sessions.

## Reproduce the arithmetic checks

Run this from the repository root using Python.

```powershell
python -B simt/examples/check_design.py
```

The checker decodes the five stored ROM words, checks all sixteen SETMASK
immediates and eight illegal-word examples, and evaluates the addresses
and additions in the hand trace. Its output is saved in
[encoding-check.txt](encoding-check.txt).

The full dispatch uses mask `0xf` and writes C[0] through C[3]. The second
dispatch uses group base 4 and mask `0x1`. It issues two reads and writes
only C[4] at byte address `0x3010`. C[5] through C[7] retain 99. The checker
validates the design example with arithmetic and bitfields. Cycle and
handshake verification belongs to the later model and RTL sessions.

- [Day 12 worksheet](../../schedule/day-12-dec-02-define-the-core.pdf)
- [Implementation and design report](../../day-12-design-report.pdf)
- [Step-by-step guide](../../day-12-step-by-step.pdf)
- [Vector-add ROM](../../../simt/examples/vector_add.hex) and [hand trace](../../../simt/examples/vector_add_trace.md)
