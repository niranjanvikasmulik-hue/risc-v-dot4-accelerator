"""Compare two-warp RTL against the independent cycle and instruction oracles."""

from itertools import zip_longest

from simt.run_memory import ROOT, runner_args
from simt.run_rtl import run_tool
from simt.two_warp_model import CASES, INPUT_A, INPUT_B, LIMIT, isolated_results, model


def write_fixture(path, case):
    starts = dict(case.starts)
    with path.open("w", encoding="ascii") as stream:
        print(LIMIT, file=stream)
        for left, right in zip(INPUT_A, INPUT_B, strict=True):
            print(f"{left:08x} {right:08x}", file=stream)
        for rom, mask in zip(case.roms, case.masks, strict=True):
            print(f"{mask:x} {len(rom)}", file=stream)
            print(*(f"{word:04x}" for word in rom), file=stream)
        for cycle in range(LIMIT):
            print(f"{starts.get(cycle, 0):x}", int(cycle in case.resets),
                  int(cycle in case.req_block), int(cycle in case.rsp_block), file=stream)


def compare_trace(case, text, expected):
    actual = [line for line in text.splitlines()
              if line.startswith(("RESET ", "REQ ", "RSP ", "STATE ", "RESULT "))]
    for row, (obs, exp) in enumerate(zip_longest(actual, expected), start=1):
        if obs != exp:
            raise AssertionError(f"{case.name}: trace row {row}\nRTL:    {obs}\nPython: {exp}")


def main():
    iverilog, vvp, output = runner_args(__doc__, 26)
    output.mkdir(parents=True, exist_ok=True)
    image = output / "two-warp.vvp"
    sources = ("simt/rtl/simt_core.sv", "simt/rtl/simt_two_warp.sv",
               "simt/tests/memory_stub.sv", "simt/tests/two_warp_tb.sv")
    run_tool([iverilog, "-g2012", "-Wall", "-s", "two_warp_tb", "-o", str(image),
              *(str(ROOT / path) for path in sources)], output, "compile.log")
    for case in CASES:
        expected, words = model(case)
        if words != isolated_results(case):
            raise AssertionError(f"{case.name}: final C differs from isolated runs")
        folder = output / case.name
        folder.mkdir(exist_ok=True)
        write_fixture(folder / "fixture.txt", case)
        (folder / "expected.txt").write_text("\n".join(expected) + "\n", encoding="ascii")
        command = [vvp, str(image)]
        if case.name == "held_request":
            command.append("+VCD")
        compare_trace(case, run_tool(command, folder, "rtl.log"), expected)
        states = [line.split() for line in expected if line.startswith("STATE ")]
        observed = len(states)
        elapsed = int(states[-1][1])  # The first accepted launch is cycle 0.
        requests = [line.split() for line in expected if line.startswith("REQ ")]
        reads = sum(ready == "1" and write == "0" for _, _, _, ready, write, *_ in requests)
        stores = sum(ready == "1" and write == "1" for _, _, _, ready, write, *_ in requests)
        blocked = sum(row[3] == "0" for row in requests)
        responses = sum(line.startswith("RSP ") for line in expected)
        print(f"PASS {case.name}: elapsed={elapsed} samples={observed} reads={reads} "
              f"stores={stores} blocked={blocked} responses={responses}")


if __name__ == "__main__":
    main()
