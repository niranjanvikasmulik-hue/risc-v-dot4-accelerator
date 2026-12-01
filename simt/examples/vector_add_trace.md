# Hand trace of the vector-add ROM

Use one shared program and dispatch two groups. A, B, and C have byte bases
`0x1000`, `0x2000`, and `0x3000`. A contains `[1,2,3,4,5]`, B contains
`[10,20,30,40,50]`, and all eight C slots start at 99. Slots 5–7 have no
valid A or B values.

## Full group

Dispatch group base 0 and mask `0xf`. With program mask `0xf`, the
effective mask is `0xf`.

| Word PC | Word | Retired effect |
| ---: | --- | --- |
| 0 | `3200` | Load r1 from A addresses `0x1000, 0x1004, 0x1008, 0x100c`. r1 = [1, 2, 3, 4]. |
| 1 | `4400` | Load r2 from B addresses `0x2000, 0x2004, 0x2008, 0x200c`. r2 = [10, 20, 30, 40]. |
| 2 | `1650` | Add r1 and r2 independently in each lane. r3 = [11, 22, 33, 44]. |
| 3 | `5600` | Store r3 at C addresses `0x3000, 0x3004, 0x3008, 0x300c` in lane order. |
| 4 | `f000` | Complete the group with busy=0, done=1, fault=0, and PC=4. |

## Tail group

Dispatch group base 4 and mask `0x1`. Start clears the new group's lane
registers and restores program mask `0xf`. The effective mask is `0x1`.

| Word PC | Word | Retired effect |
| ---: | --- | --- |
| 0 | `3200` | Read `0x1010` into lane 0 r1 = 5. Lanes 1–3 issue no reads. |
| 1 | `4400` | Read `0x2010` into lane 0 r2 = 50. Lanes 1–3 issue no reads. |
| 2 | `1650` | Lane 0 sets r3 = 55. Other lanes preserve their cleared r3 values. |
| 3 | `5600` | Store 55 at `0x3010`. All three guard words keep 99. |
| 4 | `f000` | Finish with busy=0, done=1, fault=0, and PC=4. |

## Memory checks

| C element | Byte address | Expected after both dispatches |
| ---: | --- | ---: |
| 0 | `0x3000` | 11 |
| 1 | `0x3004` | 22 |
| 2 | `0x3008` | 33 |
| 3 | `0x300c` | 44 |
| 4 | `0x3010` | 55 |
| 5 | `0x3014` | 99 |
| 6 | `0x3018` | 99 |
| 7 | `0x301c` | 99 |

The expected counts are eight reads and four stores in the full group,
and two reads and one store in the tail. This trace records instruction
retirement and accepted transactions. Simulated cycle measurements will
come from the implementation.

The ROM does not need a SETMASK instruction because start initializes the
program mask. For a separate mask exercise, use `SETMASK 0x5` (word
`0x2005`). With dispatch mask `0xf` the effective mask is `0x5`. With
dispatch mask `0x1` it is `0x1`.
