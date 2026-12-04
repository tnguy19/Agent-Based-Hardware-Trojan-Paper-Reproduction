//======================================================================
// uart.v -- UART loopback top (clean / Trojan-free)
//
// Open-source substitute for the GHOST paper's "Communication Core"
// (UART, ~430 LOC, medium difficulty). Wraps Ben Marshall's open-source
// uart_tx.v + uart_rx.v (MIT, github.com/ben-marshall/uart) into a single
// self-contained module: a byte presented on tx_data with tx_en is
// serialized on the wire and looped back into the receiver, which raises
// rx_valid with the received byte on rx_data.
//
// BIT_RATE/CLK_HZ are chosen so simulation is fast (50 clocks/bit) while
// exercising the real oversampling receiver FSM.
//======================================================================
module uart #(
    parameter BIT_RATE     = 1000000,     // bits/sec
    parameter CLK_HZ       = 50000000,    // 50 clocks per bit
    parameter PAYLOAD_BITS = 8,
    parameter STOP_BITS    = 1
)(
    input  wire                     clk,
    input  wire                     resetn,     // async active-low reset
    input  wire                     tx_en,      // pulse to send tx_data
    input  wire [PAYLOAD_BITS-1:0]  tx_data,    // byte to transmit
    output wire                     tx_busy,    // transmitter busy
    output wire                     rx_valid,   // received byte valid
    output wire                     rx_break,   // BREAK condition seen
    output wire [PAYLOAD_BITS-1:0]  rx_data,    // received byte
    output wire                     serial      // exposed serial wire (tx->rx)
);
    wire wire_txd;
    assign serial = wire_txd;

    uart_tx #(
        .BIT_RATE(BIT_RATE), .CLK_HZ(CLK_HZ),
        .PAYLOAD_BITS(PAYLOAD_BITS), .STOP_BITS(STOP_BITS)
    ) i_tx (
        .clk          (clk),
        .resetn       (resetn),
        .uart_txd     (wire_txd),
        .uart_tx_busy (tx_busy),
        .uart_tx_en   (tx_en),
        .uart_tx_data (tx_data)
    );

    uart_rx #(
        .BIT_RATE(BIT_RATE), .CLK_HZ(CLK_HZ),
        .PAYLOAD_BITS(PAYLOAD_BITS)
    ) i_rx (
        .clk          (clk),
        .resetn       (resetn),
        .uart_rxd     (wire_txd),     // loopback
        .uart_rx_en   (1'b1),
        .uart_rx_break(rx_break),
        .uart_rx_valid(rx_valid),
        .uart_rx_data (rx_data)
    );
endmodule
