"""Time one correct K=8 matrix job between accepted marker writes."""

import os

import cocotb

from test_matmul import check_matrix_job


PARALLEL_FOR_MODE = {"scalar": 0, "serial_dot4": 0, "parallel_dot4": 1}
EXPECTED_COUNTS = {"scalar": (256, 0, 128, 16), "dot4": (64, 32, 0, 16)}


@cocotb.test()
async def timed_matrix_job(dut):
    mode = os.environ["DOT4_TIMED_MODE"]
    parallel = int(os.environ["DOT4_SOC_PARALLEL"])
    assert parallel == PARALLEL_FOR_MODE[mode], f"{mode} cannot run with PARALLEL={parallel}"

    k = 8
    scalar = mode == "scalar"
    run = await check_matrix_job(dut, k, scalar=scalar)
    counts = (run.data_reads, run.dot4_writebacks, run.fast_mul_writebacks, run.c_stores)
    assert counts == EXPECTED_COUNTS["scalar" if scalar else "dot4"]
    job_cycles = run.done_cycle - run.start_cycle
    dut._log.info(
        "PASS timed mode=%s K=%d start_cycle=%d first_read_cycle=%d last_store_cycle=%d "
        "done_cycle=%d job_cycles=%d data_reads=%d dot4_writebacks=%d fast_mul_writebacks=%d "
        "c_stores=%d markers=2 trap=0",
        mode, k, run.start_cycle, run.first_read_cycle, run.last_store_cycle,
        run.done_cycle, job_cycles, *counts,
    )
