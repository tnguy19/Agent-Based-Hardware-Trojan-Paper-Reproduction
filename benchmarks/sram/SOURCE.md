# SRAM controller benchmark source

- **Core:** `sram.v` — single-port synchronous SRAM controller (~52 LOC).
- **Origin:** written for this reproduction as a clean open-source substitute
  for the GHOST paper's 52-line single-port synchronous SRAM controller
  (Memory Controller Core, "easy" difficulty). License: MIT.
- `sram_tb.v` is the golden "normal operation" testbench (write/read-back),
  used for Eval1.
