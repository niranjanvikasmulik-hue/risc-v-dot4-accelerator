"""Run the seeded SIMT vector-length regression and capture the length-17 tail."""

import argparse
import csv
from pathlib import Path
import random
import subprocess

from simt.reference import LANES, WORD_MASK
from simt.run_memory import ROOT, Trial, compile_memory, run_trial
from simt.run_rtl import find_simulator
from simt.run_vector_add import model_trial, read_rom


SEED = 20261214
LENGTHS = (1, 3, 4, 5, 17)
SLOTS = 20


def seeded_trial(length):
    rng = random.Random(SEED ^ length)
    a = [rng.getrandbits(32) for _ in range(length)]
    b = [rng.getrandbits(32) for _ in range(length)]
    a[0], b[0] = WORD_MASK, 1
    if length >= 3:
        a[1], b[1] = 0x7FFFFFFF, 1
        a[2], b[2] = (-12) & WORD_MASK, (-5) & WORD_MASK
    groups = tuple((base, (1 << min(LANES, length - base)) - 1)
                   for base in range(0, length, LANES))
    return Trial(f"length-{length}", read_rom(), tuple(a), tuple(b), groups)


def run_length(vvp, compiled, output, length):
    trial = seeded_trial(length)
    case = output / trial.name
    case.mkdir(exist_ok=True)
    seed = SEED ^ length
    (case / "seed.txt").write_text(f"base_seed={SEED}\ncase_seed={seed}\n", encoding="ascii")
    try:
        expected, expected_c = model_trial(trial, slots=SLOTS)
        trace = len(trial.groups) - 1 if length == 17 else None
        accesses, _ = run_trial(vvp, compiled, output, trial, expected, expected_c, trace_group=trace)
        if trace is not None:
            tail = [event for event in accesses if event.group == trace]
            if [(event.write, event.address) for event in tail] != [
                (False, 0x1040), (False, 0x2040), (True, 0x3040)
            ] or not (case / "tail.vcd").is_file():
                raise AssertionError("The length-17 trace did not capture the one-lane tail")
    except (AssertionError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        (case / "failure.txt").write_text(f"length={length} case_seed={seed}\n{error}\n", encoding="utf-8")
        raise

    stores = sum(event.write for event in accesses)
    return (length, seed, len(trial.groups), f"0x{trial.groups[-1][1]:x}",
            len(accesses) - stores, stores, "PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool-dir", type=Path, help="directory containing iverilog and vvp")
    parser.add_argument("--output", type=Path, default=ROOT / "build/simt/day20")
    parser.add_argument("--length", type=int, choices=LENGTHS, help="repeat one fixed-seed length")
    args = parser.parse_args()
    iverilog, vvp = find_simulator(parser, args.tool_dir)
    output = args.output.resolve()
    compiled = compile_memory(iverilog, output, slots=SLOTS)
    lengths = LENGTHS if args.length is None else (args.length,)
    rows = [run_length(vvp, compiled, output, length) for length in lengths]
    with (output / "results.csv").open("w", encoding="ascii", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("length", "case_seed", "groups", "final_mask", "reads", "stores", "status"))
        writer.writerows(rows)
    print(f"PASS Day 20: {len(rows)} seeded lengths, base seed {SEED}.")


if __name__ == "__main__":
    main()
