"""Verify the memory and PCPI transactions of a 4-by-4 DOT4 matrix kernel."""

import json
import os
from pathlib import Path
from typing import NamedTuple

import cocotb
from cocotb.triggers import Timer

from dot4_reference import dot4, matrix_product, pack_matrix_inputs
from test_soc import Memory, RESULT as C_BASE, START, STOP, cycle


RAM_BASE = 0x10000000
A_BASE = RAM_BASE
B_BASE = RAM_BASE + 0x100
SIZE = 4
WORD_MASK = 0xFFFFFFFF
SENTINEL = 0xDEADBEEF
TAIL_CYCLES = 12


class Dot4Writeback(NamedTuple):
    mask: int
    lhs: int
    rhs: int
    result: int


def expected_events(packed_a, packed_b, masks, result):
    """Emit the accepted transactions in the order required by the kernel."""
    yield Memory(START, 0xF, 0, False)
    stride = 4 * len(masks)
    for row, a_words in enumerate(packed_a):
        for col, b_words in enumerate(packed_b):
            for group, (lhs, rhs, mask) in enumerate(zip(a_words, b_words, masks, strict=True)):
                yield Memory(A_BASE + row * stride + 4 * group, 0, lhs, False)
                yield Memory(B_BASE + col * stride + 4 * group, 0, rhs, False)
                yield Dot4Writeback(mask, lhs, rhs, dot4(lhs, rhs, mask) & WORD_MASK)
            address = C_BASE + 4 * (row * SIZE + col)
            yield Memory(address, 0xF, result[row][col] & WORD_MASK, False)
    yield Memory(STOP, 0xF, 0, False)


def preload(dut, base, words):
    first_index = (base - RAM_BASE) // 4
    for offset, word in enumerate(words):
        dut.ram[first_index + offset].value = word


@cocotb.test()
async def firmware_multiplies_matrix(dut):
    k = int(os.environ.get("DOT4_MATRIX_K", "5"))
    fixtures = json.loads(Path(__file__).with_name("matrix_fixtures.json").read_text(encoding="utf-8"))
    fixture = fixtures[str(k)]
    a, b = fixture["a"], fixture["b"]
    assert len(a) == len(b[0]) == SIZE and len(b) == k
    expected_c = matrix_product(a, b)
    assert expected_c == fixture["expected"]
    packed_a, packed_b, masks = pack_matrix_inputs(a, b, pad=fixture["pad"])
    dut._log.info("K=%d masks=%s packed_vector_bytes=%d", k, [hex(mask) for mask in masks], 4 * len(masks))
    if masks[-1] != 0xF:
        lhs, rhs = packed_a[0][-1], packed_b[0][-1]
        masked = dot4(lhs, rhs, masks[-1])
        unmasked = dot4(lhs, rhs, 0xF)
        assert masked != unmasked, "The tail padding must affect the result when enabled"
        dut._log.info(
            "C[0,0] tail lhs=0x%08x rhs=0x%08x masked=%d full_mask=%d",
            lhs, rhs, masked, unmasked,
        )

    for _ in range(3):
        await cycle(dut, resetn=False)
    await Timer(1, unit="ns")
    preload(dut, A_BASE, (word for row in packed_a for word in row))
    preload(dut, B_BASE, (word for column in packed_b for word in column))
    preload(dut, C_BASE, [SENTINEL] * (SIZE * SIZE))

    expected = list(expected_events(packed_a, packed_b, masks, expected_c))
    observed = []
    done_tick = None
    max_cycles = 128 + SIZE * SIZE * (32 + 64 * len(masks))
    for tick in range(1, max_cycles + 1):
        memory, pcpi, markers = await cycle(dut)
        assert not dut.trap.value, f"CPU trapped on cycle {tick}"
        address = memory.address if memory is not None and memory.strobe else None
        assert markers == (address == START, address == STOP)
        events = []
        if pcpi is not None:
            assert pcpi.word & 0x707F == 0x0B and pcpi.word >> 25 <= 0xF
            assert pcpi.wait != pcpi.ready and pcpi.wr == pcpi.ready
            if pcpi.ready:
                events.append(Dot4Writeback(pcpi.word >> 25, pcpi.lhs, pcpi.rhs, pcpi.rd))
        if memory is not None and not memory.fetch:
            events.append(memory)

        for actual in events:
            index = len(observed)
            wanted = expected[index] if index < len(expected) else None
            assert type(actual) is type(wanted) and actual == wanted, (
                f"Cycle {tick}, event {index}: expected {wanted!r}, got {actual!r}"
            )
            observed.append(actual)
            if address == C_BASE:
                dut._log.info("Checked C[0,0] first at 0x%08x = %d", C_BASE, expected_c[0][0])
            if address == STOP:
                done_tick = tick
        if done_tick is not None and tick == done_tick + TAIL_CYCLES:
            break
    else:
        raise AssertionError(f"Timeout after {max_cycles} clocks, matched {len(observed)}/{len(expected)} events")

    assert observed == expected
    c_index = (C_BASE - RAM_BASE) // 4
    actual_c = [
        [dut.ram[c_index + row * SIZE + col].value.to_signed() for col in range(SIZE)]
        for row in range(SIZE)
    ]
    assert actual_c == expected_c
    reads = sum(isinstance(event, Memory) and not event.strobe for event in observed)
    writebacks = sum(isinstance(event, Dot4Writeback) for event in observed)
    stores = sum(isinstance(event, Memory) and C_BASE <= event.address < C_BASE + 4 * SIZE * SIZE
                 for event in observed)
    dut._log.info("Signed C = %s", actual_c)
    dut._log.info(
        "PASS matrix K=%d data_reads=%d pcpi_writebacks=%d c_stores=%d markers=2 trap=0",
        k, reads, writebacks, stores,
    )
