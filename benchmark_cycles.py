"""Validate the repeated Day 8 trials and write one CSV row per depth and mode."""

import argparse
from ast import literal_eval
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import NamedTuple
from xml.etree import ElementTree

from dot4_reference import matrix_product


DEPTHS = (8, 17)
MODES = {"scalar": "scalar", "serial_dot4": "dot4", "parallel_dot4": "dot4"}
FIXTURES = Path(__file__).resolve().parent / "tests/soc/matrix_fixtures.json"
CSV_FIELDS = ("mode", "M", "N", "K", "seed", "job_cycles", "speedup_vs_scalar")
ANSI_COLOR = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


class MarkerEdges(NamedTuple):
    start: int
    first_read: int
    last_store: int
    done: int

    @property
    def job_cycles(self):
        return self.done - self.start


def read_trial(stem, mode, k, expected, rom_digest):
    log = ANSI_COLOR.sub("", stem.with_suffix(".log").read_text(encoding="utf-8-sig"))
    matrices = re.findall(r"Signed C = (\[.*\])", log)
    if len(matrices) != 1 or literal_eval(matrices[0]) != expected:
        raise ValueError(f"{stem.name}: signed C does not match the fixture")

    cases = ElementTree.parse(stem.with_suffix(".xml")).findall(".//testcase")
    if len(cases) != 1 or cases[0].get("name") != "timed_matrix_job" or list(cases[0]):
        raise ValueError(f"{stem.name}: expected one passing timed_matrix_job")
    if re.findall(r"ROM sha256=(\w+)", log) != [rom_digest]:
        raise ValueError(f"{stem.name}: unexpected firmware ROM")

    lines = re.findall(r"PASS timed (.+)", log)
    if len(lines) != 1:
        raise ValueError(f"{stem.name}: expected one passing timing record")
    fields = dict(field.split("=", 1) for field in lines[0].split())
    outputs = len(expected) * len(expected[0])
    fast_mul = outputs * k if mode == "scalar" else 0
    dot4 = 0 if mode == "scalar" else outputs * ((k + 3) // 4)
    required = {
        "mode": mode, "K": k, "markers": 2, "trap": 0, "c_stores": outputs,
        "fast_mul_writebacks": fast_mul, "dot4_writebacks": dot4,
        "data_reads": 2 * (fast_mul + dot4),
    }
    if any(fields.get(key) != str(value) for key, value in required.items()):
        raise ValueError(f"{stem.name}: wrong mode, depth, or transaction counts")

    edges = MarkerEdges(*(int(fields[key]) for key in
                          ("start_cycle", "first_read_cycle", "last_store_cycle", "done_cycle")))
    if not (0 < edges.start < edges.first_read <= edges.last_store < edges.done):
        raise ValueError(f"{stem.name}: marker and workload edges are out of order")
    if edges.job_cycles != int(fields["job_cycles"]):
        raise ValueError(f"{stem.name}: job cycles do not equal done minus start")
    return edges


def benchmark_rows(logs, firmware, fixture_path=FIXTURES):
    fixtures = json.loads(fixture_path.read_text(encoding="utf-8"))
    for k in DEPTHS:
        fixture = fixtures[str(k)]
        expected = matrix_product(fixture["a"], fixture["b"])
        if len(fixture["b"]) != k or expected != fixture["expected"] or len(expected) != 4 or len(expected[0]) != 4:
            raise ValueError(f"K={k}: inconsistent 4-by-4 fixture")

        cycles = {}
        for mode, kernel in MODES.items():
            rom = (firmware / f"k{k}" / kernel / "fw.hex").read_text(encoding="ascii")
            digest = sha256(rom.encode("ascii")).hexdigest()
            stem = f"day08-k{k}-r{{trial}}-{mode.replace('_', '-')}"
            first, second = (read_trial(logs / stem.format(trial=trial), mode, k, expected, digest)
                             for trial in (1, 2))
            if first != second:
                raise ValueError(f"K={k} {mode}: trial edges differ: {first} versus {second}")
            cycles[mode] = first.job_cycles

        for mode, count in cycles.items():
            yield {
                "mode": mode, "M": 4, "N": 4, "K": k, "seed": fixture.get("seed", "fixed"),
                "job_cycles": count, "speedup_vs_scalar": f"{cycles['scalar'] / count:.6f}",
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logs", type=Path, default=Path("logs"))
    parser.add_argument("--firmware", type=Path, default=Path("build/day08"))
    parser.add_argument("--output", type=Path, default=Path("build/day08/cycles.csv"))
    args = parser.parse_args()
    try:
        rows = list(benchmark_rows(args.logs, args.firmware))
    except (OSError, ValueError, SyntaxError, TypeError, KeyError, ElementTree.ParseError) as error:
        parser.exit(1, f"Benchmark verification failed: {error}\n")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as work:
        staged = Path(work) / "cycles.csv"
        with staged.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        staged.replace(args.output)
    print(f"Verified {2 * len(rows)} matching trials. Wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
    main()
