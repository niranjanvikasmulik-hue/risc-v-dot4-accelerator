# Day 1–26 verification archive

These files record the completed simulation runs and SIMT design checks. The `dayNN-linux-tool-versions.txt` files record the Alpine guest tool versions. The Windows Icarus log uses `$WORKSPACE` in place of the local folder path. VCD files record simulator signals over time and can be opened in a waveform viewer such as GTKWave.

| Day | Evidence |
| --- | --- |
| [Day 1](day01/) | Verilator and Icarus register smoke tests, Python reference output, and tool versions |
| [Day 2](day02/) | Serial datapath test log, cocotb XML report, and waveform |
| [Day 3](day03/) | Scoreboard, backpressure, and reset tests with the XML report and waveform |
| [Day 4](day04/) | PicoRV32 integration test, PCPI waveform, and assembled RV32 firmware |
| [Day 5](day05/) | Unit and SoC regressions for both modes, their four waveforms, and the shared firmware |
| [Day 6](day06/) | K=5 and K=8 matrix runs in both modes, XML reports, and both ROM builds |
| [Day 7](day07/) | Three timed K=8 mode runs, XML reports, and the scalar and DOT4 ROM builds |
| [Day 8](day08/) | Two timed trials for every K=8 and K=17 mode, XML reports, tool versions, and ROM builds |
| [Day 9](day09/) | Yosys and nextpnr logs, both timing reports, mapped netlists, routed configurations, and the wrapper smoke test |
| [Day 10](day10/) | Clean-run regression and benchmark evidence, raw waveform, and annotated stall capture |
| [Day 11](day11/) | Rebuilt benchmark, K=17 operand and ROM trace, plus the fresh simulator repeat |
| [Day 12](day12/) | Single-warp SIMT design, instruction encoding checks, and the vector-add hand trace |
| [Day 13](day13/) | SIMT reference tests, directed arithmetic cases, and instruction trace |
| [Day 14](day14/) | Masked ADD RTL comparison, state snapshots, and the sparse waveform |
| [Day 15](day15/) | Accepted masked load and store edges, zero-mask check, and arithmetic regression |
| [Day 16](day16/) | Full ROM-to-memory vector add, guarded tail, and wraparound results |
| [Day 17](day17/) | DOT4 positive and negative self-tests, four-pin top, and ECP5 mapping check |
| [Day 18](day18/) | Reset-and-repeat waveform, automatic-start check, and SIMT regression |
| [Day 19](day19/) | Icarus 13.0 trace of request stalls, delayed read response, and reset recovery |
| [Day 20](day20/) | Seeded vector lengths, failure diagnostics, and the one-lane length-17 waveform |
| [Day 21](day21/) | Measured SIMT cycles, instruction and lane counters, and the independent prediction |
| [Day 22](day22/) | Clean run of the one-command SIMT launcher, dependencies, and exact table checks |
| [Day 23](day23/) | Reviewer diagram, timed SIMT demo, and evidence-backed resume bullet |
| [Day 24](day24/) | Final clean acceptance, decoded tail, and follow-up experiments |
| [Day 25](day25/) | Two-warp port contract, Python assertions, and predicted edge trace |
| [Day 26](day26/) | Two-warp RTL, five matched traces, held-request waveform, and baseline regression |

The `firmware/` folders contain the RISC-V assembly output for Days 4 through 8. The `fw.hex` file is the simulation ROM image. The `fw.lst` file contains the disassembly. The ELF, object file, and raw binary come from the same firmware build as the ROM image in each folder.

The daily [results summaries](../sprint.md#day-110-schedule-and-results) explain what each run checked. The [matrix fixtures](../../tests/soc/matrix_fixtures.json) contain the exact inputs and expected results. The [Day 8 CSV](../day-08-cycles.csv) aggregates the twelve trial records.

Day 9's `unit.json.gz` and `routed.config.gz` expand to the original Yosys
netlists and nextpnr Trellis text configurations. The timing JSON and tool logs
are plain files. The [Day 9 CSV](../day-09-fpga.csv) includes the reported Fmax,
timing result, resource counts, and critical-path endpoints for both modes.
