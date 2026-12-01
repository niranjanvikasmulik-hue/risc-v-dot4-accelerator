"""Literal fixtures shared by the Python and RTL tests."""

from typing import NamedTuple

from simt.reference import Core, LANES, REGISTERS


RIGHT = (10, 20, 30, 40)


class Case(NamedTuple):
    name: str
    dispatch_mask: int
    words: tuple[int, ...]
    left: tuple[int, ...]
    expected_dest: tuple[int, ...]
    write_masks: tuple[int, ...]
    fault: bool = False
    right: tuple[int, ...] = RIGHT
    dest: int = 3


LEFT = (1, 2, 3, 4)
FILL = 99
ADD_R3 = 0x1650
HALT = 0xF000

CASES = (
    Case("full", 0xF, (ADD_R3, HALT), LEFT, (11, 22, 33, 44), (0xF, 0)),
    Case("sparse", 0xF, (0x2005, ADD_R3, HALT), LEFT, (11, 99, 33, 99), (0, 0x5, 0)),
    Case("zero", 0xF, (0x2000, ADD_R3, HALT), LEFT, (99, 99, 99, 99), (0, 0, 0)),
    Case("wrap", 0xF, (ADD_R3, HALT), (0xFFFFFFFF, 2, 3, 4),
         (0, 22, 33, 44), (0xF, 0), right=(1, 20, 30, 40)),
    Case("dispatch_cap", 0x5, (0x200F, ADD_R3, HALT), LEFT, (11, 99, 33, 99), (0, 0x5, 0)),
    Case("alternate_registers", 0xF, (0x1138, HALT), LEFT,
         (11, 523, 1035, 1547), (0xF, 0), dest=0),
    Case("illegal_reserved", 0xF, (0x1651,), LEFT, (99, 99, 99, 99), (0,), True),
    Case("illegal_memory_word", 0xF, (0x3201,), LEFT, (99, 99, 99, 99), (0,), True),
)


def initial_registers(case):
    banks = [[(lane << 8) | reg for reg in range(REGISTERS)] for lane in range(LANES)]
    for lane, bank in enumerate(banks):
        bank[1], bank[2], bank[3] = case.left[lane], case.right[lane], FILL
    return banks


def run_case(case):
    """Yield each retirement and its post-edge state while retaining a bounded ROM."""
    core = Core()
    core.start(case.dispatch_mask)
    core.registers = initial_registers(case)
    for _ in case.words:
        record = core.step(case.words[core.pc])
        yield record, core
        if core.done:
            return
    raise AssertionError(f"{case.name}: no terminal instruction within the supplied ROM")
