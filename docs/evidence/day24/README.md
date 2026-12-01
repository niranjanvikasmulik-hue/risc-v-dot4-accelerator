# Day 24 SIMT sprint acceptance

The single-warp, four-lane SIMT prototype runs the seeded vector-add kernel
end to end in simulation. Its release evidence includes the one-lane
length-17 tail and the three reproducible tables.

## Acceptance from clean sources

- All eight launcher stages passed from a tracked source archive that
  started without build or logs directories.
- Lengths 1, 3, 4, 5, and 17 passed. Full, sparse, and zero masks,
  delayed memory, and reset recovery passed.
- The fresh scale, cycle, and group CSVs matched the tracked evidence.
- The clean length-17 VCD and accepted log match the earlier observations.
  The final store is at word PC 3, instruction 0x5600, with effective
  mask 0x1. The destination is 0x3040 and the stored value is 0xb0f2870b.
  The three guards remain 99.

The initial clean acceptance source archive uses Git tree
`6da50d03f24b6e965c0f7ddb7280539057be3d9e`. The SIMT source subtree is
`46599ce36303aa81a0a0e6a6fb1b0fc485fab045`. The Day 24 closeout records the same SIMT
source subtree and adds the acceptance and portfolio evidence. From a Git
checkout, locate the Day 24 commit by the evidence it introduced.

```powershell
git log -1 --format=%H -- docs/evidence/day24/validation.txt
```

The separate DOT4 self-test passed in simulation and both board-top modes
passed ECP5 mapping. Physical board validation remains pending the exact
board, clock, and pinout. [Board checklist](../../dot4-board-bring-up.md)

## Follow-up experiments

1. **Multi-warp scheduling.** Start with two warp contexts with separate
   PCs, masks, and register banks. Add ready-warp round robin and tag the
   owner of each outstanding read. Check that two interleaved programs
   match isolated outputs.
2. **Branch divergence and reconvergence.** Add a structured conditional
   with per-lane predicates and explicit join state. Verify that each
   lane executes its selected path and that the expected mask is
   restored at the join.
3. **Shared memory.** Add a small workgroup scratchpad with explicit
   ordering at synchronization. Demonstrate one cooperative kernel
   before comparing bank conflicts or throughput.

Retain the current single-warp command and archived counts as the baseline
for those experiments.

## Review

- [Two-minute SIMT demo](../../../simt/demo.md) and [architecture and exact command](../../../simt/README.md)
- [Clean acceptance output](clean-acceptance.txt) and [checked source trees and digests](validation.txt)
- [Annotated tail](length-17-retirement.png), [raw VCD](length-17-retirement.vcd), and [accepted events](length-17-retirement.log)
- [Cycle CSV](../day21/cycles.csv) and [group measurements](../day21/groups.csv)
- [Day 24 worksheet](../../schedule/day-24-dec-18-verify-and-close.pdf)
- [Closeout report](../../day-24-acceptance-report.pdf) and [step-by-step guide](../../day-24-step-by-step.pdf)
