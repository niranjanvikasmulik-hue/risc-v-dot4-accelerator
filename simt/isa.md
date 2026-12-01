# Four-lane SIMT ISA and interface

## Architecture

One warp shares a 16-bit word-indexed PC. The ROM exposes a 16-bit word at
the current PC. Use combinational fetch for this first interface and return
`0x0000` for unmapped ROM addresses. Each lane has eight writable registers
`r0` through `r7` of 32 bits. There is no hardwired zero register.
Data in this model is a 32-bit bit pattern. Addition wraps modulo 2^32.

## Encodings

Bits `[15:12]` always hold the opcode. Fields are unsigned indexes or
immediates. Every field marked zero must be zero.

| Instruction | Opcode | Bits [11:9] | Bits [8:6] | Bits [5:3] | Bits [2:0] |
| --- | --- | --- | --- | --- | --- |
| `ADD rd, ra, rb` | `0x1` | rd | ra | rb | 0 |
| `LD_A rd` | `0x3` | rd | 0 | 0 | 0 |
| `LD_B rd` | `0x4` | rd | 0 | 0 | 0 |
| `ST_C rs` | `0x5` | rs | 0 | 0 | 0 |
| `HALT` | `0xf` | 0 | 0 | 0 | 0 |

`SETMASK imm4` uses opcode `0x2`, zeros in bits `[11:4]`, and the mask
in bits `[3:0]`. The formats are mutually exclusive. Any other opcode,
or a nonzero reserved field, is illegal.

| Instruction | Effect on retirement |
| --- | --- |
| `ADD` | For each enabled lane, read the two source values and write their low 32-bit sum to rd. An inactive lane keeps rd. |
| `SETMASK` | Replace the program mask with the immediate. No lane register or memory traffic. |
| `LD_A` / `LD_B` | Read the selected A or B word for each enabled lane. Write each accepted response to that lane's rd. |
| `ST_C` | Write each enabled lane's rs to its corresponding C word. Each store commits at request acceptance. |
| `HALT` | Set done, clear busy, keep fault clear, and hold PC. No register or memory effect. |
| Illegal word | Set done and fault, clear busy, and hold PC. No register or memory effect from that word. |

Advance PC by one modulo 2^16 for each valid nonterminating instruction.
`SETMASK` and `HALT` act for every dispatch, including an all-zero
effective mask. An all-zero-mask arithmetic or memory instruction retires
without changing registers or generating memory requests.

## Start, reset, and completion

| Signal | Width | Direction | Meaning |
| --- | ---: | --- | --- |
| `clk`, `reset` | 1 each | In | Rising-edge clock, active-high synchronous reset |
| `start_valid` / `start_ready` | 1 each | In / Out | Dispatch accepted on a rising edge when both are high |
| `dispatch_mask` | 4 | In | Bit per lane. Latched when start is accepted |
| `group_base` | 32 | In | Index of lane 0's vector element, not a byte address |
| `a_base`, `b_base`, `c_base` | 32 each | In | Aligned data byte addresses sampled at start |
| `busy`, `done`, `fault` | 1 each | Out | Active dispatch, terminal status, illegal instruction status |

`start_ready` is high when the core is idle and reset is low. A start is
accepted only when ready is high. Accepting start latches the configuration,
clears all lane registers, sets PC to 0 and program mask to `0xf`, clears
done and fault, and sets busy. PC 0 executes after this edge. Effective mask
equals the latched dispatch mask AND the current program mask. A later
`SETMASK 0xf` cannot enable a lane outside the dispatch mask.

`done` and `fault` stay asserted after their terminal event until reset
or a new start. A normal HALT sets done with fault clear. A high reset edge
takes priority, clears all lane registers and latched dispatch fields, sets
PC to 0 and program mask to `0xf`, and clears busy, done, fault, and pending
memory state. Request/response/start handshakes are disabled while reset is
high. The memory stub resets on the same edge and discards any unanswered
read. An already accepted store remains in memory.

## One data memory port

- Request: `mem_req_valid` (out), `mem_req_ready` (in), `mem_req_write`
  (out), `mem_req_addr[31:0]` (out), `mem_req_wdata[31:0]` (out).
- Read response: `mem_rsp_valid` (in), `mem_rsp_ready` (out),
  `mem_rsp_rdata[31:0]` (in). A transfer uses a rising edge with both
  valid and ready asserted. The producer holds valid and payload until
  acceptance. Write data is zero on a read request.

Memory is word-wide with byte addressing. For lane `i`, the byte address is
`base + 4 * (group_base + i)`, using A for LD_A, B for LD_B, and C for ST_C.
The dispatch must supply aligned bases and addresses that fit the backing
memory without wraparound. Each address selects one complete 32-bit word.

Snapshot the effective mask when beginning a memory instruction. Visit enabled
lanes in ascending order, issuing one request at a time. After an accepted
read, wait for its response before issuing the next request. The earliest
read response acceptance is a later rising edge than the request. Use the
saved lane and destination to write back. Stores finish on request acceptance
and receive no response. Hold the instruction PC until the final enabled lane
completes. At retirement, advance PC once. The next instruction starts with
the then-current masks. There is no shared-memory or multi-warp state in this
version.

## Bitfield examples

- `ADD r3, r1, r2` = `0x1000 | 0x0600 | 0x0040 | 0x0010 = 0x1650`.
- `SETMASK 0x5` = `0x2000 | 0x0005 = 0x2005`. It selects lanes 0 and 2
  when the dispatch mask is `0xf`.
- The ROM format is one hexadecimal 16-bit word per line. The line index
  starting at zero is the word PC. [Sample ROM](examples/vector_add.hex)
