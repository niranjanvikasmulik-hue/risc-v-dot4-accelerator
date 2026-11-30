"""Measure cycles from request acceptance to the first valid response."""

import os

import cocotb

from test_dot4_regression import Dot4Bench, MIXED_MASK, POSITIVE_EXTREME, WAIT_CYCLES


@cocotb.test()
async def measure_unit_latency(dut):
    parallel = int(os.environ["DOT4_PARALLEL"])
    expected = {0: 4, 1: 2}[parallel]
    bench = Dot4Bench(dut)
    await bench.step(reset=True)

    for name, request in (("full_mask", POSITIVE_EXTREME), ("partial_mask", MIXED_MASK)):
        accepted = await bench.submit(request, ready=True)
        assert not accepted.rsp_valid, f"Response asserted on acceptance: {request.describe()}"
        for clocks in range(1, WAIT_CYCLES + 1):
            edge = await bench.step(ready=True)
            if edge.rsp_valid:
                break
        else:
            raise AssertionError(f"Timeout waiting for valid: {request.describe()}")
        assert clocks == expected, f"{name}: wanted {expected} clocks, observed {clocks}"
        assert (await bench.step(ready=True)).retired
        dut._log.info(
            "LATENCY PARALLEL=%d %s clocks=%d word=0x%08x",
            parallel, name, clocks, edge.result,
        )

    bench.check_totals(2, 2)
