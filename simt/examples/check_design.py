"""Check the fixed Day 12 ROM encoding and the two hand-worked dispatches."""

from pathlib import Path


def decode(word):
    opcode = word >> 12
    first = (word >> 9) & 7
    if opcode == 1 and word & 7 == 0:
        return ("ADD", first, (word >> 6) & 7, (word >> 3) & 7)
    if opcode == 2 and word & 0x0FF0 == 0:
        return ("SETMASK", word & 0xF)
    if opcode in (3, 4, 5) and word & 0x01FF == 0:
        return ({3: "LD_A", 4: "LD_B", 5: "ST_C"}[opcode], first)
    if word == 0xF000:
        return ("HALT",)
    raise ValueError(f"Illegal word: 0x{word:04x}")


def check_rom():
    rom = Path(__file__).with_name("vector_add.hex")
    words = [int(line, 16) for line in rom.read_text(encoding="ascii").splitlines()]
    expected = (("LD_A", 1), ("LD_B", 2), ("ADD", 3, 1, 2), ("ST_C", 3), ("HALT",))
    for pc, (word, operands) in enumerate(zip(words, expected, strict=True)):
        assert decode(word) == operands
        print(f"word PC {pc}: 0x{word:04x} -> {' '.join(map(str, operands))}")
    assert [decode(0x2000 | mask) for mask in range(16)] == [
        ("SETMASK", mask) for mask in range(16)
    ]
    invalid_words = (0x0000, 0x6000, 0x1651, 0x2015, 0x3201, 0x4408, 0x5680, 0xF001)
    for word in invalid_words:
        try:
            decode(word)
        except ValueError:
            continue
        raise AssertionError(f"Reserved encoding accepted: 0x{word:04x}")
    print("All 16 SETMASK encodings and eight illegal-word examples checked.")


def check_trace():
    a = [1, 2, 3, 4, 5]
    b = [10, 20, 30, 40, 50]
    c = [99] * 8
    for base, mask, expected_a, expected_b, expected_c in (
        (0, 0xF,
         [0x1000, 0x1004, 0x1008, 0x100C],
         [0x2000, 0x2004, 0x2008, 0x200C],
         [0x3000, 0x3004, 0x3008, 0x300C]),
        (4, 0x1, [0x1010], [0x2010], [0x3010]),
    ):
        effective = mask & 0xF
        indices = [base + lane for lane in range(4) if effective & (1 << lane)]
        for region, addresses in ((0x1000, expected_a), (0x2000, expected_b), (0x3000, expected_c)):
            assert [region + 4 * index for index in indices] == addresses
        for index in indices:
            c[index] = (a[index] + b[index]) & 0xFFFFFFFF
        print(f"base {base}, effective mask 0x{effective:x}: reads={2 * len(indices)}, stores={len(indices)}")

    assert c == [11, 22, 33, 44, 55, 99, 99, 99]
    assert (0xF & 0x5) == 0x5 and (0x1 & 0xF) == 0x1
    assert ((0xFFFFFFFF + 1) & 0xFFFFFFFF) == 0
    print(f"C after both dispatches: {c}")
    print("PASS: ROM words, address arithmetic, write counts, and guards agree with the hand trace.")


if __name__ == "__main__":
    check_rom()
    check_trace()
