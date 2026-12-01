"""Measure and check accepted-start-to-HALT cycles and lane activity."""

import argparse
import csv
from pathlib import Path
from typing import NamedTuple

from simt.run_memory import ROOT, compile_memory, run_trial
from simt.run_rtl import find_simulator
from simt.run_vector_add import model_trial
from simt.run_vector_scale import LENGTHS, SEED, SLOTS, seeded_trial


FIELDS = ("cycles", "retired", "lane_adds", "reads", "stores")
METRIC_COLUMNS = tuple(column for field in FIELDS for column in (field, f"expected_{field}"))


class Counts(NamedTuple):
    cycles: int
    retired: int
    lane_adds: int
    reads: int
    stores: int


class Group(NamedTuple):
    start: int
    halt: int
    observed: Counts
    expected: Counts


def read_measurements(text, trial, accesses):
    starts = {}
    retirements = [[] for _ in trial.groups]
    gates = [[] for _ in trial.groups]
    for line in text.splitlines():
        tokens = line.split()
        if tokens[:1] == ["START"]:
            _, group, cycle, base, mask = tokens
            group = int(group)
            if group in starts:
                raise AssertionError(f"{trial.name}: group {group} started twice")
            starts[group] = (int(cycle), int(base), int(mask, 16))
        elif tokens[:1] == ["RET"]:
            _, group, cycle, pc, _, done, _ = tokens
            retirements[int(group)].append((int(cycle), int(pc), int(done)))
        elif tokens[:1] == ["LANES"]:
            _, group, cycle, pc, lane_mask = tokens
            gates[int(group)].append((int(cycle), int(pc), int(lane_mask, 16)))

    if sorted(starts) != list(range(len(trial.groups))):
        raise AssertionError(f"{trial.name}: incorrect accepted start count")

    for index, (base, mask) in enumerate(trial.groups):
        start, got_base, got_mask = starts[index]
        retires, lane_gates = retirements[index], gates[index]
        if (got_base, got_mask) != (base, mask) or not retires or not retires[-1][2]:
            raise AssertionError(f"{trial.name}: wrong dispatch or HALT at group {index}")
        if [event[:2] for event in lane_gates] != [event[:2] for event in retires]:
            raise AssertionError(f"{trial.name}: missing or extra lane-gate samples at group {index}")
        if [event[2] for event in lane_gates] != [0, 0, mask, 0, 0]:
            raise AssertionError(f"{trial.name}: incorrect lane enables at group {index}")
        halt = retires[-1][0]
        writes = sum(event.group == index and event.write for event in accesses)
        reads = sum(event.group == index and not event.write for event in accesses)
        observed = Counts(halt - start, len(retires),
                          sum(event[2].bit_count() for event in lane_gates), reads, writes)
        active = mask.bit_count()
        # Two loads cost 1+2m each, ADD and HALT each cost one, and ST_C costs 1+m.
        expected = Counts(5 + 5 * active, 5, active, 2 * active, active)
        if observed != expected:
            raise AssertionError(f"{trial.name} group {index}: RTL {observed}, prediction {expected}")
        yield Group(start, halt, observed, expected)


def paired(observed, expected):
    return tuple(value for pair in zip(observed, expected, strict=True) for value in pair)


def write_csv(path, header, rows):
    with path.open("w", encoding="ascii", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool-dir", type=Path, help="directory containing iverilog and vvp")
    parser.add_argument("--output", type=Path, default=ROOT / "build/simt/day21")
    args = parser.parse_args()
    iverilog, vvp = find_simulator(parser, args.tool_dir)
    output = args.output.resolve()
    compiled = compile_memory(iverilog, output, slots=SLOTS)
    summary, details = [], []
    for length in LENGTHS:
        trial = seeded_trial(length)
        expected_accesses, expected_c = model_trial(trial, slots=SLOTS)
        accesses, _ = run_trial(vvp, compiled, output, trial, expected_accesses, expected_c, measure=True)
        log = (output / trial.name / "bus.log").read_text(encoding="utf-8")
        groups = list(read_measurements(log, trial, accesses))
        for index, ((base, mask), group) in enumerate(zip(trial.groups, groups, strict=True)):
            details.append((length, index, base, f"0x{mask:x}", group.start, group.halt,
                            *paired(group.observed, group.expected)))
        observed = Counts(*(sum(values) for values in zip(*(g.observed for g in groups), strict=True)))
        expected = Counts(*(sum(values) for values in zip(*(g.expected for g in groups), strict=True)))
        summary.append((length, SEED ^ length, len(groups), f"0x{trial.groups[-1][1]:x}",
                        *paired(observed, expected)))
        print(f"MEASURE length={length} groups={len(groups)} cycles={observed.cycles} "
              f"retired={observed.retired} lane_adds={observed.lane_adds} "
              f"reads={observed.reads} stores={observed.stores}")

    write_csv(output / "cycles.csv", ("length", "case_seed", "groups", "final_mask", *METRIC_COLUMNS), summary)
    write_csv(output / "groups.csv", ("length", "group", "base", "mask", "start_cycle", "halt_cycle",
                                      *METRIC_COLUMNS), details)
    print("PASS Day 21: measured cycles and counters match the independent prediction.")


if __name__ == "__main__":
    main()
