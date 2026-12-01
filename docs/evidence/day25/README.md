# Day 25 two-warp design and Python model

Day 25 starts the first follow-up experiment from the Day 24 closeout.
The model reuses the single-context instruction oracle for ROM effects
and independently predicts which shared-port events occur on each edge.

| Case | Independent expectation |
| --- | --- |
| `dual_add` | 12 loads and 6 stores. Full and sparse masks produce C = [0, 224, 336, 448, 1560, 99, 1784, 99]. The initial eight accepted reads alternate owners. |
| `held_request` | Warp 1 holds read address 0x1010 while warp 0 arrives and becomes valid. Accept it at cycle 7 and route value 555 back to warp 1 at cycle 11. |
| `reset_drain` | Reset at cycle 4 cancels the warp 1 read accepted at cycle 2. After relaunch, warp 0 gets the first accepted read and the expected two responses complete. |
| `fault_and_zero` | Warp 0 faults on 0xffff. Warp 1 reaches HALT with zero bus traffic. All eight guard words remain 99. |
| `held_store` | Warp 0 keeps the full 0xffffffff payload at 0x3000 across three blocked edges and the acceptance at cycle 9. Warp 1 stores next. |

The expected trace uses cycle 0 for the first launch after an initialization
reset. REQ rows show every presented request, even when ready is 0. RSP rows
show accepted responses. STATE rows sample each context's PC, busy, done, and
fault just after the rising edge. RESULT records C[0:8] in address order.

Six Python contract tests passed, including the combined C comparison against
isolated runs for all five fixtures. The directed assertions are fixed
expectations for the cycle oracle itself.

- [Design contract and run commands](../../../simt/two-warp-contract.md)
- [Cycle model](../../../simt/two_warp_model.py) and [directed assertions](../../../simt/tests/test_two_warp_model.py)
- [Python test output](model-tests.txt) and [predicted trace](expected-trace.txt)
- [Implementation report](../../day-25-two-warp-model-report.pdf) and [step-by-step guide](../../day-25-step-by-step.pdf)
