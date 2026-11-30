# Day 1–6 verification archive

These files record the completed simulation runs. The `dayNN-linux-tool-versions.txt` files record the Alpine guest tool versions. The Windows Icarus log uses `$WORKSPACE` in place of the local folder path. VCD files record simulator signals over time and can be opened in a waveform viewer such as GTKWave.

| Day | Evidence |
| --- | --- |
| [Day 1](day01/) | Verilator and Icarus register smoke tests, Python reference output, and tool versions |
| [Day 2](day02/) | Serial datapath test log, cocotb XML report, and waveform |
| [Day 3](day03/) | Scoreboard, backpressure, and reset tests with the XML report and waveform |
| [Day 4](day04/) | PicoRV32 integration test, PCPI waveform, and assembled RV32 firmware |
| [Day 5](day05/) | Unit and SoC regressions for both modes, their four waveforms, and the shared firmware |
| [Day 6](day06/) | K=5 and K=8 matrix runs in both modes, XML reports, and both ROM builds |

The `firmware/` folders contain the RISC-V assembly output for Days 4 through 6. The `fw.hex` file is the simulation ROM image. The `fw.lst` file contains the disassembly. The ELF, object file, and raw binary come from the same firmware build as the ROM image in each folder.

The daily [results summaries](../../README.md#day-16-schedule-and-results) explain what each run checked. The [Day 6 matrix fixtures](../../tests/soc/matrix_fixtures.json) contain the exact signed inputs and results for the four matrix runs.
