"""Time one verified matrix job between accepted marker writes."""

from hashlib import sha256
import os
from pathlib import Path

import cocotb

from test_matmul import SIZE, check_matrix_job


PARALLEL_FOR_MODE = {"scalar": 0, "serial_dot4": 0, "parallel_dot4": 1}


@cocotb.test()
async def timed_matrix_job(dut):
    mode = os.environ["DOT4_TIMED_MODE"]
    parallel = int(os.environ["DOT4_SOC_PARALLEL"])
    assert parallel == PARALLEL_FOR_MODE[mode], f"{mode} cannot run with PARALLEL={parallel}"

    k = int(os.environ.get("DOT4_MATRIX_K", "8"))
    scalar = mode == "scalar"
    run = await check_matrix_job(dut, k, scalar=scalar)
    outputs = SIZE * SIZE
    dot4_operations = 0 if scalar else outputs * ((k + 3) // 4)
    fast_mul_operations = outputs * k if scalar else 0
    operand_reads = 2 * (dot4_operations + fast_mul_operations)
    counts = (run.data_reads, run.dot4_writebacks, run.fast_mul_writebacks, run.c_stores)
    assert counts == (operand_reads, dot4_operations, fast_mul_operations, outputs)

    rom = Path("fw.hex").read_text(encoding="ascii")
    dut._log.info("ROM sha256=%s", sha256(rom.encode("ascii")).hexdigest())
    job_cycles = run.done_cycle - run.start_cycle
    dut._log.info(
        "PASS timed mode=%s K=%d start_cycle=%d first_read_cycle=%d last_store_cycle=%d "
        "done_cycle=%d job_cycles=%d data_reads=%d dot4_writebacks=%d fast_mul_writebacks=%d "
        "c_stores=%d markers=2 trap=0",
        mode, k, run.start_cycle, run.first_read_cycle, run.last_store_cycle,
        run.done_cycle, job_cycles, *counts,
    )
