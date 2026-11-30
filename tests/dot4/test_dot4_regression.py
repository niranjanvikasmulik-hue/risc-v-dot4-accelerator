"""Check the DOT4 ready/valid contract against the Python arithmetic model."""

from collections import deque
import os
import random
from typing import NamedTuple

import cocotb
from cocotb.triggers import ReadOnly, Timer

from dot4_reference import dot4


SEED = 0xD074
WAIT_CYCLES = 12


class Request(NamedTuple):
    a: int
    b: int
    mask: int

    def describe(self):
        return f"a=0x{self.a:08x} b=0x{self.b:08x} mask=0x{self.mask:x}"


MIXED_MASK = Request(0x04807FFF, 0x03807FFE, 0x5)
POSITIVE_EXTREME = Request(0x80808080, 0x80808080, 0xF)
NEGATIVE_EXTREME = Request(0x80808080, 0x7F7F7F7F, 0xF)


class Edge(NamedTuple):
    accepted: bool
    retired: bool
    req_ready: bool
    rsp_valid: bool
    result: int | None


class Dot4Bench:
    def __init__(self, dut):
        self.dut = dut
        self.pending = deque()
        self.accepted = 0
        self.retired = 0
        self.canceled = 0

    async def step(self, request=None, *, ready=True, reset=False):
        dut = self.dut
        # Advance out of the previous ReadOnly phase, then drive the low phase.
        await Timer(5, unit="ns")
        dut.clk.value = 0
        dut.reset.value = int(reset)
        dut.rsp_ready.value = int(ready)
        dut.req_valid.value = int(request is not None)
        if request is not None:
            dut.req_a.value = request.a
            dut.req_b.value = request.b
            dut.req_mask.value = request.mask
        await Timer(5, unit="ns")

        # Handshakes use the settled pins just before this rising edge.
        accepted = not reset and bool(dut.req_valid.value and dut.req_ready.value)
        retired = not reset and bool(dut.rsp_valid.value and dut.rsp_ready.value)
        sampled_request = None
        if accepted:
            sampled_request = Request(
                int(dut.req_a.value), int(dut.req_b.value), int(dut.req_mask.value)
            )
        retired_word = int(dut.rsp_result.value) if retired else None

        dut.clk.value = 1
        await ReadOnly()
        self.score_edge(reset, sampled_request, retired_word)
        valid = bool(dut.rsp_valid.value)
        return Edge(
            accepted, retired, bool(dut.req_ready.value), valid,
            int(dut.rsp_result.value) if valid else None,
        )

    def score_edge(self, reset, request, result):
        if reset:
            self.canceled += len(self.pending)
            self.pending.clear()
            return

        # Retire the older transaction before adding any newly accepted request.
        if result is not None:
            assert self.pending, f"Unexpected response 0x{result:08x}"
            issued, expected = self.pending.popleft()
            assert result == expected, (
                f"{issued.describe()}: got 0x{result:08x}, expected 0x{expected:08x}"
            )
            self.retired += 1
        if request is not None:
            self.pending.append((request, dot4(*request) & 0xFFFFFFFF))
            self.accepted += 1

    async def submit(self, request, *, ready=True):
        for _ in range(WAIT_CYCLES):
            edge = await self.step(request, ready=ready)
            if edge.accepted:
                return edge
        raise AssertionError(f"Timeout accepting request: {request.describe()}")

    async def await_retirement(self, request):
        for _ in range(WAIT_CYCLES):
            edge = await self.step()
            if edge.retired:
                return
        raise AssertionError(f"Timeout waiting for response: {request.describe()}")

    def check_totals(self, accepted, retired, canceled=0):
        actual = self.accepted, self.retired, self.canceled
        expected = accepted, retired, canceled
        assert actual == expected, f"Request/response/cancel totals: {actual} != {expected}"
        assert not self.pending, f"Unfinished request: {self.pending[0][0].describe()}"


@cocotb.test()
async def check_masks_extremes_and_seed(dut):
    bench = Dot4Bench(dut)
    await bench.step(reset=True)
    rng = random.Random(SEED)
    mask_sweep = [Request(MIXED_MASK.a, MIXED_MASK.b, mask) for mask in range(16)]
    extremes = [POSITIVE_EXTREME, NEGATIVE_EXTREME]
    seeded = [
        Request(rng.getrandbits(32), rng.getrandbits(32), rng.randrange(1, 16))
        for _ in range(16)
    ]
    assert dot4(*MIXED_MASK) == 16386
    assert dot4(*POSITIVE_EXTREME) == 65536
    assert dot4(*NEGATIVE_EXTREME) == -65024

    vectors = mask_sweep + extremes + seeded
    for request in vectors:
        await bench.submit(request)
        await bench.await_retirement(request)
    assert not (await bench.step()).rsp_valid, "Extra response after arithmetic sweep"
    bench.check_totals(len(vectors), len(vectors))
    dut._log.info(
        "PASS arithmetic: masks=16 extremes=2 seeded=16 matched=%d seed=0x%04x mask5=16386",
        bench.retired, SEED,
    )


@cocotb.test()
async def check_three_cycle_stall(dut):
    bench = Dot4Bench(dut)
    await bench.step(reset=True)
    first = MIXED_MASK
    waiting = NEGATIVE_EXTREME
    await bench.submit(first, ready=False)
    for _ in range(WAIT_CYCLES):
        edge = await bench.step(ready=False)
        if edge.rsp_valid:
            held_result = edge.result
            break
    else:
        raise AssertionError(f"Timeout waiting for stalled result: {first.describe()}")

    # Keep the second request presented until it actually handshakes.
    for stall_cycle in range(1, 4):
        edge = await bench.step(waiting, ready=False)
        assert edge.rsp_valid and edge.result == held_result, (
            f"Response changed on stalled edge {stall_cycle}: {first.describe()}"
        )
        assert not edge.req_ready and not edge.accepted and not edge.retired, (
            f"Unexpected handshake on stalled edge {stall_cycle}: {waiting.describe()}"
        )

    release = await bench.step(waiting, ready=True)
    assert release.retired and not release.accepted and not release.rsp_valid
    bench.check_totals(1, 1)
    await bench.submit(waiting)
    await bench.await_retirement(waiting)
    assert not (await bench.step()).rsp_valid, "Extra response after releasing stall"
    bench.check_totals(2, 2)
    dut._log.info("PASS stall: held_edges=3 first_consumed=1 total_consumed=2")


@cocotb.test()
async def check_reset_cancels_request(dut):
    # The serial engine has four arithmetic edges. Faster versions can reset earlier.
    reset_after = int(os.environ.get("DOT4_RESET_AFTER_CYCLES", "2"))
    assert 0 <= reset_after < WAIT_CYCLES, "Invalid DOT4_RESET_AFTER_CYCLES"
    bench = Dot4Bench(dut)
    await bench.step(reset=True)
    abandoned = POSITIVE_EXTREME
    edge = await bench.submit(abandoned, ready=False)
    assert not edge.rsp_valid, "Reset scenario requires an in-flight request"
    for _ in range(reset_after):
        edge = await bench.step(ready=False)
        assert not edge.rsp_valid, f"Reset must precede the result: {abandoned.describe()}"

    assert len(bench.pending) == 1
    cleared = await bench.step(reset=True)
    assert cleared.req_ready and not cleared.rsp_valid, "Reset did not clear the interface"
    bench.check_totals(1, 0, canceled=1)
    for _ in range(WAIT_CYCLES):
        edge = await bench.step()
        assert not edge.rsp_valid, f"Response after reset: {abandoned.describe()}"

    await bench.submit(MIXED_MASK)
    await bench.await_retirement(MIXED_MASK)
    assert not (await bench.step()).rsp_valid, "Extra response after fresh request"
    bench.check_totals(2, 1, canceled=1)
    dut._log.info("PASS reset: age=%d canceled=1 quiet_edges=%d fresh_consumed=1",
                  reset_after, WAIT_CYCLES)
