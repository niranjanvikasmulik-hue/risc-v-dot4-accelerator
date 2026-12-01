"""Run the masked load and store RTL checks for Day 15."""

import argparse
from pathlib import Path
from typing import NamedTuple

from simt.run_rtl import ROOT, find_simulator, run_tool


A_BASE, B_BASE, C_BASE = 0x1000, 0x2000, 0x3000
GUARD = 99


class Trial(NamedTuple):
    name: str
    rom: tuple[int, ...]
    a: tuple[int, ...]
    b: tuple[int, ...]
    groups: tuple[tuple[int, int], ...]


class Access(NamedTuple):
    group: int
    pc: int
    write: bool
    address: int
    value: int


def read_trace(text, trial):
    accesses = []
    retired = []
    last_transfer = {}
    pending = None
    result = None
    for line in text.splitlines():
        if not line.strip():
            continue
        tag, *fields = line.split()
        if tag == "REQ":
            group, cycle, pc, write = map(int, fields[:4])
            address, value = (int(x, 16) for x in fields[4:])
            key = (group, pc)
            if pending is not None or key in retired:
                raise AssertionError(f"Overlapping or late request: {line}")
            access = Access(group, pc, bool(write), address, value)
            if write:
                last_transfer[key] = cycle
                accesses.append(access)
            else:
                if value != 0:
                    raise AssertionError(f"Read drives write data: {line}")
                pending = (cycle, access)
        elif tag == "RSP":
            group, cycle, pc = map(int, fields[:3])
            if pending is None:
                raise AssertionError(f"Response without a read: {line}")
            requested, access = pending
            if (group, pc) != (access.group, access.pc) or cycle <= requested:
                raise AssertionError(f"Response does not match the outstanding read: {line}")
            accesses.append(access._replace(value=int(fields[3], 16)))
            last_transfer[(group, pc)] = cycle
            pending = None
        elif tag == "RET":
            group, cycle, pc, after, done, fault = map(int, fields)
            key = (group, pc)
            next_pc = pc if done else pc + 1
            if (pending is not None or key in retired or fault or after != next_pc
                    or (key in last_transfer and last_transfer[key] != cycle)):
                raise AssertionError(f"Invalid instruction retirement: {line}")
            if bool(done) != (pc == len(trial.rom) - 1):
                raise AssertionError(f"Unexpected termination: {line}")
            retired.append(key)
        elif tag == "RESULT":
            if result is not None:
                raise AssertionError("Duplicate C result")
            result = [int(value, 16) for value in fields]
    expected_pcs = [(group, pc) for group in range(len(trial.groups)) for pc in range(len(trial.rom))]
    if retired != expected_pcs or pending is not None or result is None:
        raise AssertionError(f"{trial.name}: incomplete retirement, responses, or C result")
    return accesses, result


def compile_memory(iverilog, folder, *, slots=8):
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / "memory.vvp"
    run_tool([iverilog, "-g2012", "-Wall", "-s", "memory_tb", f"-Pmemory_tb.SLOTS={slots}", "-o", str(output),
              str(ROOT / "simt/rtl/simt_core.sv"), str(ROOT / "simt/tests/memory_stub.sv"),
              str(ROOT / "simt/tests/memory_tb.sv")], folder, "compile.log")
    return output


def run_trial(vvp, compiled, folder, trial, expected_accesses, expected_c, *,
              trace_group=None, measure=False):
    output = folder / trial.name
    output.mkdir(exist_ok=True)
    (output / "rom.hex").write_text("".join(f"{word:04x}\n" for word in trial.rom),
                                    encoding="ascii")
    with (output / "fixture.txt").open("w", encoding="ascii") as stream:
        print(len(trial.a), len(trial.rom), len(trial.groups), file=stream)
        for left, right in zip(trial.a, trial.b, strict=True):
            print(f"{left:08x} {right:08x}", file=stream)
        for base, mask in trial.groups:
            print(base, f"{mask:x}", file=stream)
    command = [vvp, str(compiled)]
    if measure:
        command.append("+MEASURE")
    if trace_group is not None:
        (output / "tail.vcd").unlink(missing_ok=True)
        command.append(f"+TRACE_GROUP={trace_group}")
    text = run_tool(command, output, "bus.log")
    accesses, result = read_trace(text, trial)
    if len(result) != len(expected_c):
        raise AssertionError(f"{trial.name}: C has {len(result)} words, expected {len(expected_c)}")
    for index, (actual, expected) in enumerate(zip(result, expected_c, strict=True)):
        if actual != expected:
            raise AssertionError(f"{trial.name}: C[{index}] RTL=0x{actual:08x}, expected=0x{expected:08x}")
    if len(accesses) != len(expected_accesses):
        raise AssertionError(f"{trial.name}: {len(accesses)} accesses, expected {len(expected_accesses)}")
    for index, (actual, expected) in enumerate(zip(accesses, expected_accesses, strict=True)):
        if actual != expected:
            raise AssertionError(f"{trial.name}: access {index} RTL={actual}, expected={expected}")
    for access in accesses:
        direction = "W" if access.write else "R"
        print(f"{trial.name}: group={access.group} pc={access.pc} {direction} "
              f"0x{access.address:08x} = 0x{access.value:08x}")
    writes = sum(access.write for access in accesses)
    print(f"PASS {trial.name}: reads={len(accesses) - writes} stores={writes} C={result}")
    return accesses, result


def runner_args(description, day):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--tool-dir", type=Path, help="directory containing iverilog and vvp")
    parser.add_argument("--output", type=Path, default=ROOT / f"build/simt/day{day}")
    args = parser.parse_args()
    return (*find_simulator(parser, args.tool_dir), args.output.resolve())


def main():
    iverilog, vvp, output = runner_args(__doc__, 15)
    compiled = compile_memory(iverilog, output)
    rom = (0x3200, 0x5200, 0xF000)  # LD_A r1, ST_C r1, HALT
    a, b = (11, 22, 33, 44), (101, 202, 303, 404)
    sparse = Trial("masked-copy", rom, a, b, ((0, 0x5),))
    expected = [Access(0, 0, False, 0x1000, 11), Access(0, 0, False, 0x1008, 33),
                Access(0, 1, True, 0x3000, 11), Access(0, 1, True, 0x3008, 33)]
    run_trial(vvp, compiled, output, sparse, expected, [11, 99, 33, 99, 99, 99, 99, 99])
    zero = Trial("zero-mask-copy", rom, a, b, ((0, 0),))
    run_trial(vvp, compiled, output, zero, [], [GUARD] * 8)


if __name__ == "__main__":
    main()
