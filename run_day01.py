"""Run the Day 1 simulator smoke test and DOT4 reference checks."""

import argparse
from pathlib import Path
import subprocess
import sys
from xml.etree.ElementTree import parse

from cocotb_tools.runner import get_runner


PROJECT = Path(__file__).resolve().parent
SMOKE = PROJECT / "tests" / "smoke"
EXPECTED_TEST = "register_resets_captures_and_holds"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sim", default="verilator", choices=("verilator", "icarus"))
    parser.add_argument("--build-dir", type=Path, required=True)
    args = parser.parse_args()

    build_dir = args.build_dir.resolve()
    sys.path.insert(0, str(SMOKE))
    runner = get_runner(args.sim)
    runner.build(
        sources=[SMOKE / "smoke_register.sv"],
        hdl_toplevel="smoke_register",
        build_dir=build_dir,
        always=True,
    )
    results = runner.test(
        hdl_toplevel="smoke_register",
        test_module="test_smoke_register",
        build_dir=build_dir,
        test_dir=build_dir,
        seed=1,
    )
    cases = parse(results).findall(".//testcase")
    if len(cases) != 1 or cases[0].get("name") != EXPECTED_TEST:
        raise RuntimeError(f"Expected one smoke test in {results}")
    if any(child.tag in {"failure", "error", "skipped"} for child in cases[0]):
        raise RuntimeError(f"Smoke test did not pass. See {results}")

    print(f"Verified one passing {args.sim} smoke test", flush=True)
    subprocess.run([sys.executable, str(PROJECT / "dot4_reference.py")], check=True)


if __name__ == "__main__":
    main()
