# RISC-V DOT4 accelerator

Day 1 establishes the simulation workflow and signed INT8 reference arithmetic. The smoke design is an 8-bit register. Its cocotb test checks reset priority, capture, hold, and reset after a write. The DOT4 reference model supplies expected values for the datapath tests.

- [Day 1 setup and verification report](docs/day-01-setup-and-verification.pdf)
- [Verified Day 1 results and tool versions](docs/day-01-results.txt)

## Run on Linux

Use Python 3.10 or later, Verilator 5.036 or later, Bash, GNU Make, and a C++ compiler. Run these commands from the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make -C tests/smoke SIM=verilator
python dot4_reference.py
```

The Python runner also supports a separate build directory.

```bash
python run_day01.py --sim verilator --build-dir build/day01
```

## Rerun on the original Windows workstation

Open a regular PowerShell terminal in this folder and run:

```powershell
.\Run-Day01.ps1
```

This uses the portable QEMU tools and Alpine guest under the original workspace's `work/` directory. The launcher stages the current source, runs the checks, saves local logs, and shuts the guest down. `-WorkspaceRoot` can point to that existing toolchain workspace if the repository is moved. To use the installed native Windows Icarus environment, run `.\Run-Day01.ps1 -Simulator Icarus`.

## Files

| Location | Purpose |
| --- | --- |
| `tests/smoke/` | SystemVerilog register, cocotb test, and Verilator Makefile |
| `dot4_reference.py` | Signed dot product, byte packing, and matrix reference |
| `tools/windows/` | Scripts that stage and run the workspace-local Linux guest |
| `docs/` | Day 1 report and portable verification record |
| `logs/` | Raw logs from local reruns, ignored by Git |

Tool binaries, package caches, virtual environments, and guest disk images live in the toolchain workspace.
