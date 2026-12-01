"""Cycle oracle for two SIMT warp contexts sharing one data port."""

from dataclasses import dataclass

from simt.reference import Core
from simt.run_memory import A_BASE, B_BASE, C_BASE, GUARD


VECTOR_ADD = (0x3200, 0x4400, 0x1650, 0x5600, 0xF000)
MASKED_ADD = (0x2005, *VECTOR_ADD)
COPY = (0x3200, 0x5200, 0xF000)
INPUT_A = (0xFFFFFFFF, 22, 33, 44, 555, 666, 777, 888)
INPUT_B = (1, 202, 303, 404, 1005, 1006, 1007, 1008)
SLOTS = len(INPUT_A)
LIMIT = 100


@dataclass(frozen=True)
class Case:
    name: str
    roms: tuple[tuple[int, ...], tuple[int, ...]]
    masks: tuple[int, int]
    starts: tuple[tuple[int, int], ...]
    req_block: tuple[int, ...] = ()
    rsp_block: tuple[int, ...] = ()
    resets: tuple[int, ...] = ()


CASES = (
    Case("dual_add", (VECTOR_ADD, MASKED_ADD), (15, 15), ((0, 3),)),
    Case("held_request", (COPY, COPY), (1, 1), ((0, 2), (3, 1)),
         tuple(range(2, 7)), (8, 9, 10)),
    Case("reset_drain", (COPY, COPY), (1, 1), ((0, 2), (5, 3)),
         rsp_block=(3, 4), resets=(4,)),
    Case("fault_and_zero", ((0xFFFF,), VECTOR_ADD), (15, 0), ((0, 3),)),
    Case("held_store", (COPY, COPY), (1, 1), ((0, 3),),
         req_block=(6, 7, 8), rsp_block=(4,)),
)


def initial_memory():
    return {base + 4 * index: value
            for base, words in ((A_BASE, INPUT_A), (B_BASE, INPUT_B), (C_BASE, (GUARD,) * SLOTS))
            for index, value in enumerate(words)}


def isolated_plan(rom, mask, warp):
    """Derive architectural effects from the existing instruction oracle."""
    core = Core(initial_memory())
    core.start(mask, group_base=4 * warp, a_base=A_BASE, b_base=B_BASE, c_base=C_BASE)
    return tuple(core.step(word) for word in rom)


class Warp:
    """Track when the next instruction's isolated effects can retire."""

    def __init__(self, plan):
        self.plan = plan
        self.reset()

    def reset(self):
        self.pc = 0
        self.busy = self.done = self.fault = False
        self.access = 0
        self.phase = "execute"

    @property
    def request(self):
        return self.plan[self.pc].accesses[self.access] if self.phase == "request" else None

    def retire(self):
        instruction = self.plan[self.pc].instruction
        if instruction in ("HALT", "FAULT"):
            self.busy = False
            self.done = True
            self.fault = instruction == "FAULT"
        else:
            self.pc += 1
        self.phase = "execute"

    def transfer(self):
        self.access += 1
        if self.access == len(self.plan[self.pc].accesses):
            self.retire()
        else:
            self.phase = "request"

    def clock(self, start, accepted, response):
        if start and not self.busy:
            self.reset()
            self.busy = True
        elif self.busy and self.phase == "execute":
            if self.plan[self.pc].accesses:
                self.access = 0
                self.phase = "request"
            else:
                self.retire()
        elif response or (accepted and accepted.write):
            self.transfer()
        elif accepted:
            self.phase = "response"


def model(case):
    """Return the edge trace through completion and all stored words."""
    warps = [Warp(isolated_plan(rom, mask, index))
             for index, (rom, mask) in enumerate(zip(case.roms, case.masks, strict=True))]
    memory = initial_memory()
    prefer = 0
    held = pending = None
    start_edges = dict(case.starts)
    trace = []
    for cycle in range(LIMIT):
        start = start_edges.get(cycle, 0)
        grant = accepted = response = None
        if cycle in case.resets:
            trace.append(f"RESET {cycle}")
            for warp in warps:
                warp.reset()
            prefer = 0
            held = pending = None
        else:
            if pending is not None:
                if cycle not in case.rsp_block:
                    response, access = pending
                    trace.append(f"RSP {cycle} {response} {access.value:08x}")
                    pending = None
            else:
                grant = held
                if grant is None:
                    grant = next((warp for warp in (prefer, 1 - prefer)
                                  if warps[warp].request is not None), None)
                if grant is not None:
                    access = warps[grant].request
                    ready = cycle not in case.req_block
                    value = access.value if access.write else 0
                    trace.append(f"REQ {cycle} {grant} {int(ready)} {int(access.write)} "
                                 f"{access.address:08x} {value:08x}")
                    if ready:
                        accepted = access
                        prefer = 1 - grant
                        held = None
                        if access.write:
                            memory[access.address] = access.value
                        else:
                            assert access.value == memory[access.address]
                            pending = (grant, access)
                    else:
                        held = grant
            for index, warp in enumerate(warps):
                warp.clock(start & (1 << index), accepted if grant == index else None,
                           response == index)
        state = " ".join(f"{w.pc} {int(w.busy)} {int(w.done)} {int(w.fault)}" for w in warps)
        trace.append(f"STATE {cycle} {state}")
        if all(warp.done for warp in warps):
            result = tuple(memory[C_BASE + 4 * index] for index in range(SLOTS))
            trace.append("RESULT " + " ".join(f"{word:08x}" for word in result))
            return trace, result
    raise RuntimeError(f"{case.name}: exceeded {LIMIT} edge samples")


def isolated_results(case):
    expected = [GUARD] * SLOTS
    for warp, (rom, mask) in enumerate(zip(case.roms, case.masks, strict=True)):
        for instruction in isolated_plan(rom, mask, warp):
            for access in instruction.accesses:
                if access.write:
                    expected[(access.address - C_BASE) // 4] = access.value
    return tuple(expected)


def main():
    for case in CASES:
        trace, words = model(case)
        if words != isolated_results(case):
            raise AssertionError(f"{case.name}: shared result differs from isolated outputs")
        print(f"CASE {case.name}")
        print("\n".join(trace))


if __name__ == "__main__":
    main()
