# Day 16 vector-add kernel

Both RTL and Python execute the five words already defined on Day 12.
The runner copies that ROM into each simulation directory. Group base is
an element index. The tail mask is (1 << active_lanes) - 1.

| Fixture | Dispatches (base, mask) | Accepted reads | Accepted stores | Final C words |
| --- | --- | ---: | ---: | --- |
| Length 4 | (0, 0xf) | 8 | 4 | [11, 22, 33, 44, 99, 99, 99, 99] |
| Length 5 | (0, 0xf), (4, 0x1) | 10 | 5 | [11, 22, 33, 44, 55, 99, 99, 99] |
| Wrap length 5 | (0, 0xf), (4, 0x1) | 10 | 5 | [0, 0, 33, 44, 3, 99, 99, 99] |

For length 5 the only tail reads are 0x1010 and 0x2010. Its only store is
55 at 0x3010. The three later C addresses retain 99. A separate run
deliberately widened this final mask to 0xf. The simulator rejected the
first invalid tail read at 0x1014.

## Run

From the original repository location in Windows PowerShell:

```powershell
$ws = (Resolve-Path ../..).Path
$sim = Join-Path $ws 'work/gpu-tools/ucrt64/bin'
python -B -m unittest -v simt.tests.test_reference simt.tests.test_vector_add
python -B -m simt.run_vector_add --tool-dir $sim
```

When Icarus is on PATH, omit the tool-dir argument. The vector runner
writes build/simt/day16 by default. A fresh output directory reproduced
all transactions and final outputs. The output comparison checks every
accepted address, direction, and data word in order.

- [Day 12 ROM](../../../simt/examples/vector_add.hex) and [kernel runner](../../../simt/run_vector_add.py)
- Length 4 [fixture](length-4.fixture.txt) and [edge log](length-4.log)
- Length 5 [fixture](length-5.fixture.txt) and [edge log](length-5.log)
- Wrap length 5 [fixture](wrap-length-5.fixture.txt) and [edge log](wrap-length-5.log)
- [Failed bad-tail case](bad-tail.log) and its [modified fixture](bad-tail.fixture.txt)
- [Python tests](python-tests.txt) and [verified RTL results](vector-results.txt)
- [Kernel report](../../day-16-vector-add-report.pdf) and [step-by-step guide](../../day-16-step-by-step.pdf)
