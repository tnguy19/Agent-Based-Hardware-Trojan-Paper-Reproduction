# AES-128 benchmark source

- **Core:** `aes_128.v`, `round.v`, `table.v`
- **Origin:** Homer Hsing, "tiny_aes" (OpenCores / github.com/freecores/tiny_aes)
- **License:** Apache License 2.0
- **Why:** This is the exact open-source AES-128 encryption core referenced by the
  GHOST paper (Listing 2 compiles `aes_128.v round.v table.v`). One-block-per-cycle
  pipelined AES-128 encryption, 128-bit key, 768 LOC (hard-difficulty design).
- `aes_128_tb.v` is the upstream golden-vector testbench (used as the Eval1 "normal
  operation" testbench: FIPS-197 test vector must still produce the correct ciphertext).
