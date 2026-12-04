# UART controller benchmark source

- **Cores:** `uart_tx.v`, `uart_rx.v` (Ben Marshall, github.com/ben-marshall/uart, MIT),
  wrapped by `uart.v` (loopback top written for this project, MIT).
- **Why:** Open-source substitute for the GHOST paper's Communication Core
  (UART, ~430 LOC, medium difficulty). Full oversampling 8-N-1 transmitter +
  receiver FSMs.
- `uart_tb.v` is the golden loopback testbench (Eval1). `LICENSE.uart` is the
  upstream MIT license.
