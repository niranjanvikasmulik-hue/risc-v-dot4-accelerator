"""Compare the complete SIMT vector-add kernel against the Python reference."""

from simt.reference import Core, LANES, WORD_MASK
from simt.run_memory import (
    A_BASE, B_BASE, C_BASE, GUARD, ROOT, Access, Trial, compile_memory, run_trial, runner_args,
)


ROM = ROOT / "simt/examples/vector_add.hex"
C_SLOTS = 8


def read_rom():
    return tuple(int(line, 16) for line in ROM.read_text(encoding="ascii").splitlines())


def kernel_trials():
    words = read_rom()
    for name, a, b in (
        ("length-4", (1, 2, 3, 4), (10, 20, 30, 40)),
        ("length-5", (1, 2, 3, 4, 5), (10, 20, 30, 40, 50)),
        ("wrap-length-5", (0xFFFFFFFF, 0x80000000, 3, 4, 0xFFFFFFFE),
         (1, 0x80000000, 30, 40, 5)),
    ):
        groups = tuple((base, (1 << min(LANES, len(a) - base)) - 1)
                       for base in range(0, len(a), LANES))
        yield Trial(name, words, a, b, groups)


def model_trial(trial, *, slots=C_SLOTS):
    memory = {base + 4 * index: value for base, words in
              ((A_BASE, trial.a), (B_BASE, trial.b), (C_BASE, (GUARD,) * slots))
              for index, value in enumerate(words)}
    core = Core(memory)
    accesses = []
    for group, (base, mask) in enumerate(trial.groups):
        core.start(mask, group_base=base, a_base=A_BASE, b_base=B_BASE, c_base=C_BASE)
        for _ in trial.rom:
            record = core.step(trial.rom[core.pc])
            accesses.extend(Access(group, record.pc, *access) for access in record.accesses)
            if core.done:
                break
        if not core.done or core.fault or core.pc != len(trial.rom) - 1:
            raise AssertionError(f"{trial.name}: Python dispatch {group} did not reach HALT")

    n = len(trial.a)
    result = [memory[C_BASE + 4 * index] for index in range(slots)]
    expected = [(left + right) & WORD_MASK for left, right in zip(trial.a, trial.b, strict=True)]
    expected += [GUARD] * (slots - n)
    if result != expected:
        raise AssertionError(f"{trial.name}: Python result or guards differ: {result}")
    reads = [access.address for access in accesses if not access.write]
    writes = [access.address for access in accesses if access.write]
    expected_reads = sorted(base + 4 * index for base in (A_BASE, B_BASE) for index in range(n))
    expected_writes = [C_BASE + 4 * index for index in range(n)]
    if sorted(reads) != expected_reads or writes != expected_writes:
        raise AssertionError(f"{trial.name}: Python traffic does not cover exactly 2N reads and N stores")
    return accesses, result


def main():
    iverilog, vvp, output = runner_args(__doc__, 16)
    compiled = compile_memory(iverilog, output)
    for trial in kernel_trials():
        expected_accesses, expected_c = model_trial(trial)
        run_trial(vvp, compiled, output, trial, expected_accesses, expected_c)


if __name__ == "__main__":
    main()
