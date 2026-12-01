# Two-warp shared memory port

Day 25 extends the Day 24 simulation baseline with a second four-lane
context. Each context has a local instruction fetch port, word PC, masks,
register file, and start/busy/done/fault signals. The two contexts can advance
local instructions independently. The round robin schedules requests from
ready contexts at the shared data port.

```mermaid
flowchart LR
    W0["Warp 0<br/>PC, ROM, masks, registers"] -->|request| RR["Round-robin request grant<br/>stable during a stall"]
    W1["Warp 1<br/>PC, ROM, masks, registers"] -->|request| RR
    RR -->|accepted request| MEM["Memory port<br/>at most one outstanding read"]
    RR -->|accepted read owner| TAG["One-bit response owner"]
    MEM -->|read response| TAG
    TAG -->|owner 0| W0
    TAG -->|owner 1| W1
```

## Per-edge rules

1. Drive start, reset, and block controls before the rising edge. A context
   accepts a launch on its own start valid and ready. Launch latches its
   configuration and resets its PC and lane state.
2. With no outstanding read, select the preferred requester if it is valid.
   Otherwise select the other context if it is valid. Reset initially
   prefers warp 0. Advance preference to the other context **only** after
   accepting a load or store.
3. If valid is high and ready is low, latch the selected context. Hold the
   request owner, address, operation, and store payload until acceptance or
   reset. The single-warp cores already hold their own requests stable.
4. An accepted store commits at that edge. An accepted read records the
   owner and blocks new requests until its response is accepted. The backend
   can hold a response and must respond at a later edge. Route the response
   valid and ready handshake using the recorded owner.
5. A common synchronous reset clears both contexts, the stalled grant,
   outstanding read state, and the memory stub's pending response. Writes
   accepted before reset remain committed in the stub. The backend must
   cancel an unanswered read on reset before accepting fresh requests.

If both contexts keep requesting and the backend continues to accept and
respond, consecutive accepted requests alternate. A skipped context can
rejoin when ready. A delayed read holds the shared port, and local operations
in the other context can still retire.

## Model and scope

Each case uses immutable A/B inputs and disjoint output regions. The existing
instruction oracle provides a per-context plan of retirements and memory
effects. The cycle model releases those effects with shared-port timing and
compares C with the combined results of isolated execution. The plan assumes
no inter-warp memory dependencies. The RTL itself accepts the existing ISA
and bus contract from each core, with arbitration at the memory interface.

From the repository root, Python 3.10 or newer is sufficient for the model.

```powershell
python -B -m unittest -v simt.tests.test_two_warp_model
python -B -m simt.two_warp_model
```

[Day 25 test results and predicted traces](../docs/evidence/day25/README.md)
