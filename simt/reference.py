"""Instruction-level reference for the four-lane SIMT core."""

from typing import NamedTuple

from simt.isa import decode


LANES = 4
REGISTERS = 8
FULL_MASK = (1 << LANES) - 1
WORD_MASK = (1 << 32) - 1


class MemoryAccess(NamedTuple):
    write: bool
    address: int
    value: int


class Retirement(NamedTuple):
    pc: int
    word: int
    instruction: str
    effective_mask: int
    writes: tuple[tuple[int, int, int], ...]
    accesses: tuple[MemoryAccess, ...]


class Core:
    def __init__(self, memory=None):
        self.memory = {} if memory is None else memory
        self.reset()

    @property
    def effective_mask(self):
        return self.dispatch_mask & self.program_mask

    def reset(self):
        self.registers = [[0] * REGISTERS for _ in range(LANES)]
        self.pc = 0
        self.dispatch_mask = 0
        self.program_mask = FULL_MASK
        self.group_base = 0
        self.bases = {"LD_A": 0, "LD_B": 0, "ST_C": 0}
        self.busy = False
        self.done = False
        self.fault = False

    def start(self, dispatch_mask, *, group_base=0, a_base=0, b_base=0, c_base=0):
        """Apply an accepted dispatch. Memory contents persist between dispatches."""
        if self.busy:
            raise RuntimeError("Cannot start a dispatch while busy")
        if not 0 <= dispatch_mask <= FULL_MASK or not 0 <= group_base <= WORD_MASK:
            raise ValueError("Invalid dispatch mask or group base")
        if any(base & 3 or not 0 <= base <= WORD_MASK for base in (a_base, b_base, c_base)):
            raise ValueError("Memory bases must be aligned 32-bit byte addresses")
        self.reset()
        self.dispatch_mask = dispatch_mask
        self.group_base = group_base
        self.bases = {"LD_A": a_base, "LD_B": b_base, "ST_C": c_base}
        self.busy = True

    def step(self, word):
        """Apply one instruction's architectural effects, independent of bus timing."""
        if not self.busy:
            raise RuntimeError("Instruction retirement requires an active dispatch")
        pc = self.pc
        mask = self.effective_mask
        writes = []
        accesses = []
        try:
            operation, *operands = decode(word)
        except ValueError:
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
        elif operation in self.bases:
            register = operands[0]
            base = self.bases[operation]
            targets = [(lane, base + 4 * (self.group_base + lane))
                       for lane in range(LANES) if mask & (1 << lane)]
            if any(address > WORD_MASK or address not in self.memory for _, address in targets):
                raise ValueError("Memory instruction touches an unmapped word")
            store = operation == "ST_C"
            for lane, address in targets:
                if store:
                    value = self.registers[lane][register]
                    self.memory[address] = value
                else:
                    value = self.memory[address] & WORD_MASK
                    self.registers[lane][register] = value
                    writes.append((lane, register, value))
                accesses.append(MemoryAccess(store, address, value))

        if operation in {"HALT", "FAULT"}:
            self.busy = False
            self.done = True
            self.fault = operation == "FAULT"
        else:
            self.pc = (pc + 1) & 0xFFFF
        return Retirement(pc, word, operation, mask, tuple(writes), tuple(accesses))
