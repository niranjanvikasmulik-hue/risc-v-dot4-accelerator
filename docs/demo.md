# Two-minute DOT4 demo

Open the signed matrix log, the stall waveform, and both comparison tables
before starting. Use the README commands to build the evidence live.

| Time | Show | Say |
| --- | --- | --- |
| 0:00-0:25 | [Datapath](../README.md#datapath) | "The PCPI bridge receives a custom operation from PicoRV32. Each operand packs four signed bytes. The lane mask drops inactive products and the hardware returns a signed 32-bit sum." |
| 0:25-0:55 | [K=17 trial](evidence/day10/day08-k17-r1-parallel-dot4.log) and [fixture](../tests/soc/matrix_fixtures.json) | "Every mode produces all 16 expected C values. The first row is [1651, 20167, 35335, 15079]. At K=17 the final group uses mask 0x1. Its first tail contributes 7,620. Including the poisoned padding would give 37,023." |
| 0:55-1:20 | [Held response](evidence/day10/held-response.png) and [cycle table](day-10-cycles.csv) | "When ready is low, valid and 16,386 hold across three rising edges. Scalar takes 6,591 cycles, serial DOT4 3,183, and parallel DOT4 3,023 at K=17. The two DOT4 modes run the same ROM. Two fewer clocks for each of 80 DOT4 instructions account for the 160-cycle difference." |
| 1:20-2:00 | [FPGA comparison](day-10-fpga.csv) and [timing paths](evidence/day09/) | "The standalone parallel block uses four DSPs versus one in serial, plus 35 LUT4s and 45 flip-flops. Its critical path is 7.45 ns versus 12.94 ns. Both routes pass 50 MHz. The job table reports RTL simulation cycles. The FPGA table reports standalone post-route estimates." |

## Resume bullets

- Designed and verified a custom RV32 DOT4 accelerator in SystemVerilog, integrating serial and four-lane signed INT8 datapaths with PicoRV32 over PCPI and verifying masks, reset, backpressure, and writeback with cocotb and Verilator.
- Reduced simulated job cycles from 6,591 to 3,023 (2.18x cycle-count speedup) for a 4-by-4 signed INT8 matrix product at K=17 versus an RV32M scalar kernel, checking all 16 outputs against a Python reference across repeated trials.
