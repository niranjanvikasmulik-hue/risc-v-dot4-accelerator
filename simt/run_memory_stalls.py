"""Run the directed SIMT memory backpressure and reset checks."""

from simt.run_memory import ROOT, runner_args
from simt.run_rtl import run_tool


def main():
    iverilog, vvp, output = runner_args(__doc__, 19)
    output.mkdir(parents=True, exist_ok=True)
    sources = ("simt/rtl/simt_core.sv", "simt/tests/memory_stub.sv",
               "simt/tests/test_memory_stalls.sv")
    run_tool([iverilog, "-g2012", "-Wall", "-s", "test_memory_stalls", "-o", "stalls.vvp",
              *(str(ROOT / path) for path in sources)], output, "compile.log")
    log = run_tool([vvp, "stalls.vvp"], output, "stalls.log")
    if "PASS Day 19:" not in log:
        raise AssertionError("Directed checks did not reach completion")
    events = ("REQ ", "RSP ", "ADV ", "LOAD_WRITE ", "STALL ", "RESPONSE_WAIT ",
              "ABORT ", "RESET_CLEARED ", "COUNTS ", "PASS ")
    print("\n".join(line for line in log.splitlines() if line.startswith(events)))


if __name__ == "__main__":
    main()
