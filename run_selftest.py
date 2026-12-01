"""Run the DOT4 self-test benches with Icarus Verilog."""

import argparse
from pathlib import Path

from simt.run_rtl import ROOT, find_simulator, run_tool


def run_check(day, top, extra_rtl=()):
    parser = argparse.ArgumentParser(description=f"Run the Day {day} DOT4 self-test")
    parser.add_argument("--tool-dir", type=Path, help="directory containing iverilog and vvp")
    parser.add_argument("--output", type=Path, default=ROOT / f"build/selftest/day{day}")
    args = parser.parse_args()
    iverilog, vvp = find_simulator(parser, args.tool_dir)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    rtl = ("dot4.sv", "dot4_selftest.sv", *extra_rtl)
    bench = ("selftest_check.sv", f"{top}.sv")
    sources = [str(ROOT / "rtl" / name) for name in rtl]
    sources += [str(ROOT / "tests/selftest" / name) for name in bench]
    run_tool([iverilog, "-g2012", "-Wall", "-s", top, "-o", "selftest.vvp", *sources],
             output, "compile.log")
    log = run_tool([vvp, "selftest.vvp"], output, "selftest.log")
    if f"PASS Day {day}:" not in log:
        raise AssertionError("Self-test did not reach its completion marker")
    events = ("START ", "REQ ", "RSP ", "DONE ", "RESET ", "AUTO_START ", "HOLD ", "PASS ")
    print("\n".join(line for line in log.splitlines() if line.startswith(events)), flush=True)


if __name__ == "__main__":
    run_check(17, "test_selftest")
