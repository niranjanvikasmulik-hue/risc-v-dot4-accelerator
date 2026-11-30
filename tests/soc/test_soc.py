"""Boot the real core, execute one DOT4, and check the accepted RAM write."""

from typing import NamedTuple

import cocotb
from cocotb.triggers import ReadOnly, Timer

from dot4_reference import dot4


START = 0x10000400
RESULT = 0x10000200
STOP = 0x10000404
LOOP = 0x24
CUSTOM_WORD = 0x1E62838B
OPERAND = 0x80808080
MAX_CYCLES = 200
TAIL_CYCLES = 12


class Memory(NamedTuple):
    address: int
    strobe: int
    data: int
    fetch: bool


class Pcpi(NamedTuple):
    word: int
    lhs: int
    rhs: int
    wait: bool
    ready: bool
    wr: bool
    rd: int
    fast_mul_rd: int | None = None


async def cycle(dut, *, resetn=True, sample_fast_mul=False):
    await Timer(5, unit="ns")
    dut.clk.value = 0
    dut.resetn.value = int(resetn)
    await Timer(5, unit="ns")

    memory = None
    pcpi = None
    markers = False, False
    if resetn:
        if dut.mem_valid.value and dut.mem_ready.value:
            strobe = int(dut.mem_wstrb.value)
            data = dut.mem_wdata.value if strobe else dut.mem_rdata.value
            memory = Memory(int(dut.mem_addr.value), strobe, int(data),
                            bool(dut.mem_instr.value))
        if dut.pcpi_valid.value:
            fast_mul_rd = None
            if sample_fast_mul and dut.cpu.pcpi_mul_ready.value:
                assert dut.cpu.pcpi_mul_wr.value
                fast_mul_rd = int(dut.cpu.pcpi_mul_rd.value)
            pcpi = Pcpi(
                int(dut.pcpi_insn.value), int(dut.pcpi_rs1.value),
                int(dut.pcpi_rs2.value), bool(dut.pcpi_wait.value),
                bool(dut.pcpi_ready.value), bool(dut.pcpi_wr.value),
                int(dut.pcpi_rd.value), fast_mul_rd,
            )
        markers = bool(dut.marker_start.value), bool(dut.marker_stop.value)

    dut.clk.value = 1
    await ReadOnly()
    return memory, pcpi, markers


@cocotb.test()
async def firmware_stores_dot4_result(dut):
    for _ in range(3):
        await cycle(dut, resetn=False)

    expected = dot4(OPERAND, OPERAND, 0xF)
    assert expected == 65536
    writes_expected = [
        Memory(START, 0xF, 0, False),
        Memory(RESULT, 0xF, expected, False),
        Memory(STOP, 0xF, 0, False),
    ]
    writes = []
    first_fetch = None
    finished = None
    loop_fetches = 0
    wait_edges = 0
    completions = 0

    for tick in range(1, MAX_CYCLES + 1):
        memory, pcpi, markers = await cycle(dut)
        assert not dut.trap.value, f"CPU trapped on cycle {tick}"

        if pcpi is not None:
            assert (pcpi.word, pcpi.lhs, pcpi.rhs) == (CUSTOM_WORD, OPERAND, OPERAND)
            assert pcpi.wait != pcpi.ready and pcpi.wr == pcpi.ready
            wait_edges += int(pcpi.wait)
            if pcpi.ready:
                assert len(writes) == 1 and completions == 0 and pcpi.rd == expected
                completions += 1
                dut._log.info("PCPI writeback 0x%08x on cycle %d", pcpi.rd, tick)

        address = memory.address if memory is not None and memory.strobe else None
        assert markers == (address == START, address == STOP)
        if address is not None:
            assert len(writes) < len(writes_expected), f"Extra write: {memory}"
            assert memory == writes_expected[len(writes)], f"Unexpected write: {memory}"
            writes.append(memory)
            if address == RESULT:
                assert completions == 1
                dut._log.info("RAM store 0x%08x -> 0x%08x on cycle %d", expected, address, tick)
            if address == STOP:
                finished = tick
        elif memory is not None and memory.fetch:
            if first_fetch is None:
                first_fetch = memory
                assert first_fetch == Memory(0, 0, 0x808082B7, True)
            if finished is not None and memory.address == LOOP:
                loop_fetches += 1

        if finished is not None and tick == finished + TAIL_CYCLES:
            break
    else:
        raise AssertionError(f"Timeout after {MAX_CYCLES} cycles, writes={writes}")

    assert first_fetch is not None and writes == writes_expected
    assert completions == 1 and wait_edges > 0 and loop_fetches >= 2
    assert int(dut.ram[0x200 // 4].value) == expected
    dut._log.info(
        "PASS firmware: pcpi_writebacks=1 wait_edges=%d ram_stores=1 markers=2 "
        "loop_fetches=%d trap=0 RAM[128]=0x%08x", wait_edges, loop_fetches, expected,
    )
