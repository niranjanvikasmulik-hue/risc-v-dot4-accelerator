"""Replay C[0,0] and check the Day 10 waveform for the Day 11 review."""

from hashlib import sha256
import json
from pathlib import Path
import re

from benchmark_cycles import read_trial
from dot4_reference import dot4, matrix_product, pack_matrix_inputs


ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = ROOT / "docs/evidence/day10"
FIXTURE = ROOT / "tests/soc/matrix_fixtures.json"


def replay_matrix():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))["17"]
    a, b = fixture["a"], fixture["b"]
    expected = matrix_product(a, b)
    assert expected == fixture["expected"]
    packed_a, packed_b, masks = pack_matrix_inputs(a, b, pad=fixture["pad"])
    assert masks == [0xF] * 4 + [0x1]

    print(f"K=17 fixture, seed {fixture['seed']}, C[0,0]")
    print("Group  A word      B word      Mask  DOT4 sum  Running sum")
    running = 0
    for group, (left, right, mask) in enumerate(zip(packed_a[0], packed_b[0], masks, strict=True)):
        partial = dot4(left, right, mask)
        running += partial
        print(f"{group:>5}  0x{left:08x}  0x{right:08x}  0x{mask:x}   {partial:>8}  {running:>11}")
    assert running == expected[0][0] == 1651

    lhs, rhs = packed_a[0][-1], packed_b[0][-1]
    assert lhs == 0x63636381 and rhs == 0x636363C4
    masked, full = dot4(lhs, rhs, 0x1), dot4(lhs, rhs, 0xF)
    assert (masked, full, full - masked) == (7620, 37023, 29403)
    print(f"Tail: mask 0x1 = {masked}, mask 0xf = {full}, excluded padding = {full - masked}")

    rom = (ARCHIVE / "firmware/k17/dot4/fw.hex").read_text(encoding="ascii")
    tail_pc = 0x54
    word = int(rom.splitlines()[tail_pc // 4], 16)
    assert word == 0x03EE8F8B and word & 0x7F == 0x0B
    assert (word >> 12) & 7 == 0 and (word >> 25) & 0x7F == masks[-1]
    print(f"ROM at byte PC 0x{tail_pc:02x}: 0x{word:08x}, opcode 0x0b, mask {(word >> 25) & 0xf:#x}")

    stem = ARCHIVE / "day08-k17-r1-parallel-dot4"
    log = stem.with_suffix(".log").read_text(encoding="utf-8-sig")
    assert f"tail lhs=0x{lhs:08x} rhs=0x{rhs:08x} masked={masked} full_mask={full}" in log
    assert f"Checked C[0,0] first at 0x10000200 = {running}" in log
    edges = read_trial(stem, "parallel_dot4", 17, expected, sha256(rom.encode("ascii")).hexdigest())
    print(f"Accepted marker edges: {edges.done} - {edges.start} = {edges.job_cycles} cycles")
    print("Verified signed C:")
    for row in expected:
        print(" ".join(f"{value:>7}" for value in row))


def port_frames(path):
    """Read timestamped states for the scalar and binary-vector top-level ports."""
    header, events = path.read_text(encoding="ascii").split("$enddefinitions $end", 1)
    assert "$timescale 1ps $end" in header
    scope = header.split("$scope module $rootio $end", 1)[1].split("$upscope", 1)[0]
    signals = dict(re.findall(r"\$var wire \d+ (\S+) (\w+)", scope))
    state = {}
    frames = re.split(r"(?m)^#(\d+)[ \t]*$", events)
    for timestamp, changes in zip(frames[1::2], frames[2::2], strict=True):
        for line in changes.splitlines():
            if not line.strip():
                continue
            bits, symbol = line[1:].split() if line.startswith("b") else (line[0], line[1:])
            if symbol in signals:
                state[signals[symbol]] = int(bits, 2)
        yield int(timestamp), state.copy()


def check_stall():
    frames = list(port_frames(ARCHIVE / "parallel-stall.vcd"))
    rising = {ps: (before, after) for (_, before), (ps, after) in zip(frames, frames[1:])
              if not before["clk"] and after["clk"]}
    print("\nParallel unit backpressure (standalone VCD)")
    print("Edge/ns   valid  ready  request ready  result before edge  outcome")
    for ps in (1430001, 1440001, 1450001):
        before, after = rising[ps]
        for state in (before, after):
            assert state["req_valid"] and not state["req_ready"]
            assert state["rsp_valid"] and not state["rsp_ready"] and state["rsp_result"] == 16386
        print(f"{ps / 1000:>8.3f}      1      0              0               16386  held")

    before, after = rising[1460001]
    assert before["rsp_valid"] and before["rsp_ready"] and before["rsp_result"] == 16386
    assert before["req_valid"] and not before["req_ready"]
    assert not after["rsp_valid"] and after["req_ready"]
    print("1460.001      1      1              0               16386  transferred")
    print("PASS: matrix trace, ROM decode, accepted markers, and stall edges match the saved evidence.")


if __name__ == "__main__":
    replay_matrix()
    check_stall()
