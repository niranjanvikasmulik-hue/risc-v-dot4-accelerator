"""Decode the 16-bit ISA in simt/isa.md."""


def decode(word):
    if not 0 <= word <= 0xFFFF:
        raise ValueError(f"Word is outside the 16-bit ISA: {word}")
    opcode = word >> 12
    first = (word >> 9) & 7
    if opcode == 1 and (word & 7) == 0:
        return ("ADD", first, (word >> 6) & 7, (word >> 3) & 7)
    if opcode == 2 and (word & 0x0FF0) == 0:
        return ("SETMASK", word & 0xF)
    if opcode in (3, 4, 5) and (word & 0x01FF) == 0:
        return ({3: "LD_A", 4: "LD_B", 5: "ST_C"}[opcode], first)
    if word == 0xF000:
        return ("HALT",)
    raise ValueError(f"Illegal word: 0x{word:04x}")
