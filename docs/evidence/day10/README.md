# Day 10 clean-run evidence

The clean run started from the Day 9 source tree (Git tree
`f1a71204d37bfc3fb1c88cc5fd6d4aef6e6381c2`). The project archive had
no existing build or log directories. The Windows launchers used the
prepared local Alpine QEMU guest, RISC-V cross-binutils, and pinned FPGA tools.

- `day05-unit-*` and `day05-soc-*` hold the fresh Verilator/cocotb logs
  and XML. Each unit suite has four passing tests. Each SoC smoke suite
  has one passing test.
- `day08-k*-r*-*` holds all twelve fresh timing trials, and `firmware/`
  holds the four ROM images that bind those trials to exact instructions.
  The [K=17 parallel log](day08-k17-r1-parallel-dot4.log) includes the
  signed matrix, tail calculation, and accepted marker edges.
- [Annotated stall](held-response.png) and [raw waveform](parallel-stall.vcd).
  Open the `$rootio` scope and inspect `clk`, `req_valid`, `req_ready`,
  `rsp_valid`, `rsp_ready`, and `rsp_result`. The 1 ps VCD resolution
  places the stalled rising edges at 1430, 1440, and 1450 ns. The response
  transfers at 1460 ns when ready is asserted.
- [FPGA file digests](fpga-sha256.json) record the fresh timing JSON and
  original Trellis text configuration for each mode. Those four outputs
  matched the [Day 9 route archive](../day09/) byte for byte.

From the repository root, rebuild the benchmark CSV using only Python.

```powershell
$e = 'docs/evidence/day10'
python benchmark_cycles.py --logs $e --firmware "$e/firmware" `
    --output build/day10/check-cycles.csv
(Get-FileHash build/day10/check-cycles.csv).Hash -eq
    (Get-FileHash docs/day-10-cycles.csv).Hash
```

The collector checks each passing XML, the full result matrix, marker
ordering and transaction counts, recorded ROM hashes, and agreement between
the two trials per mode and K. The cycle and FPGA CSVs matched the prior
milestone CSVs byte for byte.
