# Day 26 two-warp RTL verification

The wrapper instantiates two copies of the existing four-lane core and
arbitrates their memory requests. Each retains an independent ROM interface
and local controls. The shared request mux uses round robin at acceptance
and locks the grant during backpressure. One owner bit routes the outstanding
read response. Both contexts and the memory stub share reset.

## Run the RTL test

From the repository root, with Python 3.10 or newer and Icarus Verilog on
PATH, run:

```powershell
python -B -m simt.run_two_warp
```

On the original workstation, point the runner at its portable tools.

```powershell
$tools = 'Documents/Codex/2026-11-26/ho/work/gpu-tools/ucrt64/bin'
$sim = Join-Path $env:USERPROFILE $tools
python -B -m simt.run_two_warp --tool-dir $sim
python -B -m simt.run_demo --tool-dir $sim
```

## Checked results

| Case | Elapsed cycles | State samples | Accepted reads | Stores | Blocked request samples | Accepted responses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `dual_add` | 34 | 35 | 12 | 6 | 0 | 12 |
| `held_request` | 16 | 17 | 2 | 2 | 5 | 2 |
| `reset_drain` | 13 | 14 | 3 | 2 | 0 | 2 |
| `fault_and_zero` | 5 | 6 | 0 | 0 | 0 | 0 |
| `held_store` | 11 | 12 | 2 | 2 | 3 | 2 |

Elapsed cycles are the difference between the first launch edge, cycle 0,
and the edge on which both contexts report done. The state sample count
includes both endpoints. In the reset case, elapsed cycles include reset and
relaunch. Its three accepted loads include the canceled pre-reset read.
These are functional simulation measurements on the directed fixture stub.

All request and response rows, 84 state samples, and five complete output
arrays matched the Python trace. In a temporary copy of the RTL, removing
grant hold changed the stalled address on cycle 5. Sending all responses to
warp 0 misrouted the first warp 1 response on cycle 5 and led to a timeout.
Fixed priority changed the selected requester on cycle 4. The baseline
launcher also passed its eight stages and matched three evidence CSVs.

## Read the held-request waveform

The VCD uses 1 ps timescale. Trial cycle 0 rises at 15 ns. In the VCD,
expand the DUT and view `warp_req_valid`, `grant`, `held`,
`mem_req_valid`, `mem_req_ready`, `mem_req_addr`, `read_pending`,
`read_owner`, `warp_rsp_valid`, and `mem_rsp_valid`.

| Event | Trial cycle | Rising edge |
| --- | ---: | ---: |
| Warp 1 first presents the blocked read at 0x1010 | 2 | 35 ns |
| Both warps have requests; warp 1 still owns the stalled port | 5 | 65 ns |
| Accept warp 1 read, address 0x1010 | 7 | 85 ns |
| Deliver 0x0000022b to warp 1 only | 11 | 125 ns |
| Accept warp 0 read, address 0x1000 | 12 | 135 ns |

- [RTL wrapper](../../../simt/rtl/simt_two_warp.sv), [testbench](../../../simt/tests/two_warp_tb.sv), and [runner](../../../simt/run_two_warp.py)
- [RTL summary](rtl-summary.txt), [all observed edges](observed-trace.txt), and [raw held-request VCD](held-request.vcd)
- [Negative checks](negative-checks.txt) and [single-warp regression](baseline.txt)
- [Implementation report](../../day-26-two-warp-rtl-report.pdf) and [step-by-step guide](../../day-26-step-by-step.pdf)
