# DOT4 board bring-up checklist

The four-pin top is `rtl/dot4_board_top.sv`. Compile it with
`rtl/dot4_selftest.sv` and `rtl/dot4.sv`. A logical high at the top's
reset input asserts reset. The release is synchronized to the clock.
The top starts one run after reset and holds its verdict until reset.
The outputs pass and fail are active high at the RTL boundary.

## Fill in from official board documentation

| Item | Record before a board build |
| --- | --- |
| Board | Manufacturer, exact model, and PCB revision |
| FPGA | Family, exact part, package, and speed grade |
| Clock | Oscillator frequency, assigned clock pin, and I/O standard |
| Reset | Reset source and pin, active polarity, and board input standard |
| Indicators | Two LED pins or equivalent indicators, their polarity, and I/O standards |
| Programming | Supported programmer, connection, tool/driver, and target selection or mode straps |
| Evidence | Official schematic or constraint-file source with the board revision |

These board-specific fields are awaiting identification. Use the board
schematic or its official master constraints to resolve them. Translate
the board reset and status polarities at the board boundary as required.
The top needs a usable reset source and two status outputs for this form
of the demo.

## Bring up the actual board

1. Set the target part and package, map the four ports, and constrain the
   actual oscillator frequency. Select PARALLEL=0 for the first build
   or PARALLEL=1 for the parallel implementation.
2. Synthesize, place and route, and check timing and pin assignments.
   Generate the board-supported programming image.
3. Connect the supported programmer. Use the documented programming
   flow for the identified board and record the selected device and image.
4. Assert and release reset. Observe the PASS indicator with FAIL clear.
   Repeat reset and confirm that the verdict clears and becomes PASS again.
5. Save the actual clock, datapath mode, tool versions, constraint file,
   build command, timing report, and photo or recorded indicator result.

Day 17 mapped both variants with Yosys for ECP5 and verified four top
ports. This is a synthesis check. The actual board clock, target part
and package, pin placement, routing, programming, and observation will
come from the identified board. [Mapping summary](evidence/day17/synthesis-summary.txt)
