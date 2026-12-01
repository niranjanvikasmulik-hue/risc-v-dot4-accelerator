"""Compile and compare the SIMT arithmetic RTL against the Python reference."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess

from simt.reference import Core
from simt.tests.cases import CASES, initial_registers, run_case


ROOT = Path(__file__).resolve().parents[1]
SPARSE_CASE = next(i for i, case in enumerate(CASES) if case.name == "sparse")


def run_tool(command, output, log):
    tools = str(Path(command[0]).parent)
    environment = {**os.environ, "PATH": tools + os.pathsep + os.environ.get("PATH", "")}
    result = subprocess.run(command, cwd=output, env=environment, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, check=False, timeout=60)
    (output / log).write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"{command[0]} exited {result.returncode}. See {output / log}")
    return result.stdout


def write_cases(path):
    with path.open("w", encoding="ascii") as stream:
        print(len(CASES), file=stream)
        for case_id, case in enumerate(CASES):
            print(case_id, f"{case.dispatch_mask:x}", len(case.words), file=stream)
            print(" ".join(f"{word:04x}" for word in case.words), file=stream)
            for bank in initial_registers(case):
                print(" ".join(f"{value:08x}" for value in bank), file=stream)


def reference_state(core, ready=None):
    control = (core.pc, core.dispatch_mask, core.program_mask, int(core.busy),
               int(core.done), int(core.fault), int(not core.busy) if ready is None else ready)
    return control + tuple(value for bank in core.registers for value in bank)


def compare_state(tokens, want, where):
    if len(tokens) != len(want):
        raise AssertionError(f"{where}: incomplete RTL snapshot")
    got = [int(token, 16) for token in tokens]
    controls = ("PC", "dispatch mask", "program mask", "busy", "done", "fault", "start ready")
    for index, (actual, expected) in enumerate(zip(got, want, strict=True)):
        if actual != expected:
            field = controls[index] if index < len(controls) else (
                f"lane {(index - len(controls)) // 8} r{(index - len(controls)) % 8}"
            )
            raise AssertionError(f"{where}: {field} RTL=0x{actual:x}, Python=0x{expected:x}")


def compare_trials(text, case_ids):
    rows = iter(line.split() for line in text.splitlines()
                if line.startswith(("RESET ", "START ", "STEP ")))
    checked = 0
    for case_id in case_ids:
        case = CASES[case_id]
        core = Core()
        reset = next(rows, [])
        if reset[:2] != ["RESET", str(case_id)]:
            raise AssertionError(f"{case.name}: missing reset snapshot")
        compare_state(reset[2:], reference_state(core, ready=0), f"{case.name} reset")
        core.start(case.dispatch_mask)
        start = next(rows, [])
        if start[:2] != ["START", str(case_id)]:
            raise AssertionError(f"{case.name}: missing start snapshot")
        compare_state(start[2:], reference_state(core), f"{case.name} start")
        for index, (record, core) in enumerate(run_case(case)):
            where = f"{case.name} pc={record.pc} mask=0x{record.effective_mask:x}"
            step = next(rows, [])
            if step[:3] != ["STEP", str(case_id), str(index)]:
                raise AssertionError(f"{where}: missing retirement")
            write_mask = sum(1 << lane for lane, _, _ in record.writes)
            pre = (record.pc, record.word, record.effective_mask, write_mask)
            if tuple(int(value, 16) for value in step[3:7]) != pre:
                raise AssertionError(f"{where}: unexpected PC, instruction, mask, or lane writes")
            compare_state(step[7:], reference_state(core), where)
            checked += 1
        print(f"PASS {case.name}: r{case.dest}={[bank[case.dest] for bank in core.registers]},"
              f" final_pc={core.pc}, fault={int(core.fault)}")
    if next(rows, None) is not None:
        raise AssertionError("Unexpected extra RTL state snapshot")
    return checked


def find_simulator(parser, tool_dir):
    search_path = str(tool_dir.resolve()) if tool_dir else None
    iverilog = shutil.which("iverilog", path=search_path)
    vvp = shutil.which("vvp", path=search_path)
    if not iverilog or not vvp:
        parser.error("iverilog and vvp are required on PATH or in --tool-dir")
    return iverilog, vvp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool-dir", type=Path, help="directory containing iverilog and vvp")
    parser.add_argument("--output", type=Path, default=ROOT / "build/simt/day14")
    args = parser.parse_args()
    iverilog, vvp = find_simulator(parser, args.tool_dir)

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    write_cases(output / "cases.txt")
    run_tool([iverilog, "-g2012", "-Wall", "-s", "simt_tb", "-o", "simt.vvp",
              str(ROOT / "simt/rtl/simt_core.sv"), str(ROOT / "simt/tests/simt_tb.sv")],
             output, "compile.log")
    log = run_tool([vvp, "simt.vvp"], output, "rtl.log")
    total = compare_trials(log, range(len(CASES)))
    print(f"Checked {total} instruction-edge snapshots across {len(CASES)} RTL trials.")
    wave = output / "masked-add.vcd"
    wave.unlink(missing_ok=True)
    sparse = run_tool([vvp, "simt.vvp", f"+CASE={SPARSE_CASE}", "+VCD"], output, "sparse.log")
    compare_trials(sparse, (SPARSE_CASE,))
    if not wave.is_file():
        raise AssertionError("Sparse run did not produce its waveform")
    print("Sparse replay produced masked-add.vcd.")


if __name__ == "__main__":
    main()
