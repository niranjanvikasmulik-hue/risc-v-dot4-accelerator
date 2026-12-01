"""Reproduce the full SIMT regression and its tracked evidence tables."""

import argparse
from pathlib import Path
import subprocess
import sys

from simt.run_rtl import ROOT, find_simulator, run_tool


PYTHON_STAGES = (
    ("isa", ("simt/examples/check_design.py",)),
    ("python", ("-m", "unittest", "-v", "simt.tests.test_reference", "simt.tests.test_vector_add")),
)
RTL_STAGES = (
    ("arithmetic", "simt.run_rtl"),
    ("memory", "simt.run_memory"),
    ("vector-add", "simt.run_vector_add"),
    ("stall-reset", "simt.run_memory_stalls"),
    ("scale", "simt.run_vector_scale"),
    ("metrics", "simt.run_vector_metrics"),
)
REFERENCES = (
    ("scale/results.csv", "docs/evidence/day20/results.csv"),
    ("metrics/cycles.csv", "docs/evidence/day21/cycles.csv"),
    ("metrics/groups.csv", "docs/evidence/day21/groups.csv"),
)


def run_stage(name, arguments, output):
    log = output / f"{name}.log"
    with log.open("w", encoding="utf-8") as stream:
        result = subprocess.run([sys.executable, "-B", *arguments], cwd=ROOT,
                                stdout=stream, stderr=subprocess.STDOUT, timeout=120, check=False)
    if result.returncode:
        raise RuntimeError(f"{name} exited {result.returncode}. See {log.name} in the output directory.")
    print(f"PASS {name} ({log.name})", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool-dir", type=Path, help="directory containing iverilog and vvp")
    parser.add_argument("--output", type=Path, default=ROOT / "build/simt/demo")
    args = parser.parse_args()
    iverilog, vvp = find_simulator(parser, args.tool_dir)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    tool_args = ["--tool-dir", str(args.tool_dir.resolve())] if args.tool_dir else []
    try:
        compiler = run_tool([iverilog, "-V"], output, "iverilog-version.log").splitlines()[0]
        runtime = run_tool([vvp, "-V"], output, "vvp-version.log").splitlines()[0]
        versions = [f"Python {sys.version.split()[0]}", compiler.strip(), runtime.strip(),
                    "Python dependencies: standard library"]
        (output / "dependencies.txt").write_text("\n".join(versions) + "\n", encoding="utf-8")
        print("\n".join(versions), flush=True)
        for name, arguments in PYTHON_STAGES:
            run_stage(name, arguments, output)
        for name, module in RTL_STAGES:
            run_stage(name, ("-m", module, "--output", str(output / name), *tool_args), output)
        for generated, reference in REFERENCES:
            # Universal-newline text reads handle Git's Windows line-ending conversion.
            actual_csv = (output / generated).read_text(encoding="ascii")
            expected_csv = (ROOT / reference).read_text(encoding="ascii")
            if actual_csv != expected_csv:
                raise RuntimeError(f"{generated} differs from tracked reference {reference}")
            print(f"MATCH {generated}", flush=True)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"FAIL SIMT demo: {error}\n")

    print(f"PASS Day 22: {len(PYTHON_STAGES) + len(RTL_STAGES)} stages and {len(REFERENCES)} evidence tables.",
          flush=True)


if __name__ == "__main__":
    main()
