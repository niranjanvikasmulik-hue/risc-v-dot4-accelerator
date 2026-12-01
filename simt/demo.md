# Two-minute four-lane SIMT demo

Before the demo, open the [architecture and launch command](README.md),
the [length-17 accepted events](../docs/evidence/day20/length-17-tail.log),
the [tail waveform](../docs/evidence/day20/length-17-tail.png), and the
[clean-run summary](../docs/evidence/day22/clean-run.txt).
Run the documented launcher once so the new logs are ready to show.

## 0:00–0:25 · Architecture

**Show** the architecture diagram and its single shared PC.

> This is a four-lane SIMT core in SystemVerilog. One shared program counter
> fetches an instruction for four independent register banks. The dispatch
> and program masks select the lanes that may write or access memory.
> The memory port serves the enabled lanes one at a time.

## 0:25–0:55 · Correct length-17 output

**Show** the archived RESULT row or the fresh
`build/simt/demo/scale/length-17/bus.log`. Keep the hex words on screen.

> I ran the same five-word vector-add program across five dispatches.
> Python checked every result bit pattern and the order of all accepted
> memory accesses. The first sum wraps to zero. The last valid word is
> b0f2870b, followed by three guard words that still contain 99.

```text
C[0:4]   00000000 80000000 ffffffef 980e3760
C[4:8]   044dc2b5 79d20287 80e7be8c 51773d0b
C[8:12]  f3a75824 c610021f 3adc62ed 25d83693
C[12:16] 365b8623 a3bac931 23c50fc5 11e39612
C[16:20] b0f2870b 00000063 00000063 00000063
```

The displayed ranges use an exclusive end index. All values are 32-bit hex.

## 0:55–1:30 · Explain the masked tail

**Show** the tail waveform and the two reads and single store in the
accepted-event log.

> The fifth group starts at element 16 with effective mask one. Only lane
> zero reads A at 1040 hex and B at 2040 hex. At word PC three the ST C
> instruction issues one store, at address 3040 hex. The tail takes ten
> simulated cycles. All five groups take 110 cycles under this memory model.

## 1:30–2:00 · Show reproducibility

**Show** the eight PASS lines and the three MATCH lines from the clean run.

> The command compiles the RTL, regenerates inputs, exercises masks,
> memory stalls and reset recovery, then compares the generated tables.
> The cycle counts are accepted-start to HALT simulation cycles. The
> reference model and raw traces are linked from the README so a reviewer
> can check the result directly.

## Resume bullet

- Designed and verified a four-lane, single-warp SIMT core in SystemVerilog with a custom 16-bit ISA, masked register writes, and serialized memory handshakes. Used Icarus Verilog and a Python reference to validate fixed-seed vector add at lengths 1, 3, 4, 5, and 17, including tail masking, overflow, backpressure, and reset recovery.

The separate DOT4 board top was synthesized and checked in simulation.
The physical board run awaits the actual model, clock, and pin assignment.
[Board bring-up checklist](../docs/dot4-board-bring-up.md)
