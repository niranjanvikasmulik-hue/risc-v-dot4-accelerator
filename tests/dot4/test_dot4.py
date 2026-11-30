"""Day 2 directed checks of the single-multiplier DOT4 datapath."""

import cocotb
from cocotb.triggers import Timer

from dot4_reference import dot4


VECTORS = (
    ("positive extreme", 0x80808080, 0x80808080, 0xF, 65536),
    ("negative extreme", 0x80808080, 0x7F7F7F7F, 0xF, -65024),
    ("all masked", 0x80808080, 0x80808080, 0x0, 0),
)


async def tick(dut):
    dut.clk.value = 0
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(5, unit="ns")


async def check_vector(dut, name, a, b, mask, expected):
    assert int(dut.req_ready.value) == 1, f"{name}: request slot is busy"
    assert int(dut.rsp_valid.value) == 0, f"{name}: unexpected response"
    dut.req_a.value = a
    dut.req_b.value = b
    dut.req_mask.value = mask
    dut.req_valid.value = 1
    dut.rsp_ready.value = 0
    await tick(dut)

    # Change the live inputs after acceptance to check the captured operands.
    dut.req_valid.value = 0
    dut.req_a.value = 0
    dut.req_b.value = 0
    dut.req_mask.value = 0
    assert int(dut.req_ready.value) == 0, f"{name}: did not accept the request"
    assert int(dut.rsp_valid.value) == 0, f"{name}: response on capture edge"

    for cycles in range(1, 9):
        await tick(dut)
        assert int(dut.req_ready.value) == 0, f"{name}: reopened while busy"
        if int(dut.rsp_valid.value):
            break
    else:
        raise AssertionError(f"{name}: no response within eight cycles")

    assert cycles == 4, f"{name}: expected four cycles, got {cycles}"
    assert dot4(a, b, mask) == expected, f"{name}: reference mismatch"
    expected_bits = expected & 0xFFFFFFFF
    result = int(dut.rsp_result.value)
    assert result == expected_bits, (
        f"{name}: 0x{result:08x} != 0x{expected_bits:08x}"
    )

    await tick(dut)
    assert int(dut.rsp_valid.value) == 1, f"{name}: lost a stalled response"
    assert int(dut.rsp_result.value) == result, f"{name}: changed stalled result"
    assert int(dut.req_ready.value) == 0, f"{name}: accepted during response"

    dut.rsp_ready.value = 1
    await tick(dut)
    assert int(dut.rsp_valid.value) == 0, f"{name}: did not retire the response"
    assert int(dut.req_ready.value) == 1, f"{name}: slot did not reopen"
    dut._log.info("PASS %s: %d (0x%08x), %d cycles", name, expected, result, cycles)


@cocotb.test()
async def directed_vectors(dut):
    dut.reset.value = 1
    dut.req_valid.value = 0
    dut.req_a.value = 0
    dut.req_b.value = 0
    dut.req_mask.value = 0
    dut.rsp_ready.value = 0
    await tick(dut)
    dut.reset.value = 0

    for vector in VECTORS:
        await check_vector(dut, *vector)
