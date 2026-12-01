# Day 13 Python reference

The model executes the arithmetic checkpoint of the SIMT instruction set.
It holds one shared word PC and four banks of eight 32-bit registers.
ADD writes only the effective mask's lanes, SETMASK changes the program
mask, and HALT holds its PC and sets done. This checkpoint faults on
unsupported memory words. The Day 12 decoder still recognizes their
architectural encodings.

Run from the repository root with Python 3.10 or later.

```powershell
python -B simt/examples/check_design.py
python -B -m unittest -v simt.tests.test_reference
python -B -m simt.tests.test_reference
```

Three unittest methods exercise eight directed programs plus lifecycle and
mask checks. The trace prints the word PC, operation, effective mask, and
destination writes. In the sparse case only lanes 0 and 2 write r3 and the
other two retain 99. The wrap case explicitly seeds lane 0 with
0xffffffff and 1.

- [Model](../../../simt/reference.py) and [directed cases](../../../simt/tests/cases.py)
- [Test output](python-tests.txt) and [instruction trace](instruction-trace.txt)
- [Report](../../day-13-model-report.pdf) and [step-by-step guide](../../day-13-step-by-step.pdf)
