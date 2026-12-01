"""Instruction-level reference for the first SIMT arithmetic milestone."""

from typing import NamedTuple

from simt.isa import decode


LANES = 4
REGISTERS = 8
FULL_MASK = (1 << LANES) - 1
WORD_MASK = (1 << 32) - 1
IMPLEMENTED = {"ADD", "SETMASK", "HALT"}


class Retirement(NamedTuple):
    pc: int
    word: int
    instruction: str
    effective_mask: int
    writes: tuple[tuple[int, int, int], ...]


class Core:
    def __init__(self):
        self.reset()

    @property
    def effective_mask(self):
        return self.dispatch_mask & self.program_mask

    def reset(self):
        self.registers = [[0] * REGISTERS for _ in range(LANES)]
        self.pc = 0
        self.dispatch_mask = 0
        self.program_mask = FULL_MASK
        self.busy = False
        self.done = False
        self.fault = False

    def start(self, dispatch_mask):
        """Apply an accepted dispatch. The caller supplies the idle handshake."""
        if self.busy:
            raise RuntimeError("Cannot start a dispatch while busy")
        if not 0 <= dispatch_mask <= FULL_MASK:
            raise ValueError("Dispatch mask must fit in four bits")
        self.reset()
        self.dispatch_mask = dispatch_mask
        self.busy = True

    def step(self, word):
        """Retire the word supplied at the current word PC."""
        if not self.busy:
            raise RuntimeError("Instruction retirement requires an active dispatch")
        pc = self.pc
        mask = self.effective_mask
        writes = []
        try:
            operation, *operands = decode(word)
        except ValueError:
            operation = "FAULT"

        if operation not in IMPLEMENTED:
            operation = "FAULT"
        if operation == "ADD":
            dest, left, right = operands
            for lane, registers in enumerate(self.registers):
                if mask & (1 << lane):
                    value = (registers[left] + registers[right]) & WORD_MASK
                    registers[dest] = value
                    writes.append((lane, dest, value))
        elif operation == "SETMASK":
            self.program_mask = operands[0]

        if operation in {"HALT", "FAULT"}:
            self.busy = False
            self.done = True
            self.fault = operation == "FAULT"
        else:
            self.pc = (pc + 1) & 0xFFFF
        return Retirement(pc, word, operation, mask, tuple(writes))
