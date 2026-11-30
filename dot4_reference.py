"""Golden arithmetic and input packing for the January RISC-V DOT4 project."""


def pack4(lanes):
    """Pack four signed bytes, with lane zero in the least-significant byte."""
    lanes = tuple(lanes)
    if len(lanes) != 4 or any(not -128 <= value <= 127 for value in lanes):
        raise ValueError("Provide exactly four signed 8-bit lane values")
    return int.from_bytes(bytes(value & 0xFF for value in lanes), "little")


def dot4(a_word, b_word, mask=0xF):
    """Return the signed dot product of the selected byte lanes."""
    if not 0 <= mask <= 0xF:
        raise ValueError("The active-lane mask must fit in four bits")
    a = [int.from_bytes(bytes([value]), "little", signed=True)
         for value in a_word.to_bytes(4, "little")]
    b = [int.from_bytes(bytes([value]), "little", signed=True)
         for value in b_word.to_bytes(4, "little")]
    return sum(a[lane] * b[lane] for lane in range(4) if mask & (1 << lane))


def matrix_product(a, b):
    """Reference C = A @ B using ordinary signed Python integers."""
    columns = _columns(a, b)
    return [[sum(x * y for x, y in zip(row, column, strict=True))
             for column in columns] for row in a]


def pack_matrix_inputs(a, b, pad=0):
    """Return packed A rows, packed B columns, and one mask per word."""
    columns = _columns(a, b)
    depth = len(b)
    starts = range(0, depth, 4)
    masks = [(1 << min(4, depth - start)) - 1 for start in starts]

    def pack_vector(vector):
        words = []
        for start in starts:
            lanes = list(vector[start:start + 4])
            lanes.extend([pad] * (4 - len(lanes)))
            words.append(pack4(lanes))
        return words

    return [pack_vector(row) for row in a], [pack_vector(col) for col in columns], masks


def _columns(a, b):
    if not a or not b or not b[0]:
        raise ValueError("A and B must be nonempty matrices")
    if any(len(row) != len(b) for row in a):
        raise ValueError("Each row of A must have one entry per row of B")
    if any(len(row) != len(b[0]) for row in b):
        raise ValueError("Every row of B must have the same width")
    return list(zip(*b, strict=True))


if __name__ == "__main__":
    print("All four -128 x -128 products:", dot4(0x80808080, 0x80808080))
    print("All lanes masked:", dot4(0x80808080, 0x80808080, 0))
    print("Lanes 0 and 2 active:", dot4(0x04807FFF, 0x03807FFE, 0x5))
    a = [[-128, 127, 1, -1, 7]]
    b = [[-1], [2], [3], [4], [-5]]
    packed_a, packed_b, masks = pack_matrix_inputs(a, b, pad=99)
    result = sum(dot4(x, y, m) for x, y, m in zip(packed_a[0], packed_b[0], masks, strict=True))
    assert [[result]] == matrix_product(a, b)
    print("One matrix result with poisoned tail padding:", result)
