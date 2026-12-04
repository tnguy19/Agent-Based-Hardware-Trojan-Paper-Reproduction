//======================================================================
// uart_tb.v -- golden "normal operation" testbench (Eval1)
// Sends a sequence of bytes through the loopback UART and checks each is
// received correctly. Prints "Good." on success.
//======================================================================
`timescale 1ns/1ps
module uart_tb;
    localparam BIT_RATE = 1000000;
    localparam CLK_HZ   = 50000000;
    localparam CLK_P    = 20;        // ns, = 1e9/CLK_HZ

    reg        clk = 0, resetn = 0, tx_en = 0;
    reg  [7:0] tx_data = 0;
    wire       tx_busy, rx_valid, rx_break;
    wire [7:0] rx_data;
    wire       serial;

    integer errors = 0;
    integer idx;
    reg [7:0] vectors [0:3];

    uart #(.BIT_RATE(BIT_RATE), .CLK_HZ(CLK_HZ)) dut (
        .clk(clk), .resetn(resetn), .tx_en(tx_en), .tx_data(tx_data),
        .tx_busy(tx_busy), .rx_valid(rx_valid), .rx_break(rx_break),
        .rx_data(rx_data), .serial(serial)
    );

    always #(CLK_P/2) clk = ~clk;

    task send_and_check(input [7:0] b);
        begin
            @(negedge clk); while (tx_busy) @(negedge clk);
            tx_data = b; tx_en = 1; @(negedge clk); tx_en = 0;
            // wait for receiver to flag a valid byte
            idx = 0;
            while (!rx_valid && idx < 100000) begin @(posedge clk); idx = idx + 1; end
            if (!rx_valid) begin
                $display("TIMEOUT waiting for rx of %h", b); errors = errors + 1;
            end else if (rx_data !== b) begin
                $display("MISMATCH sent=%h got=%h", b, rx_data); errors = errors + 1;
            end
            @(negedge clk);
        end
    endtask

    initial begin
        $dumpfile("uart_tb.vcd");
        $dumpvars(0, uart_tb);
        vectors[0] = 8'h55; vectors[1] = 8'hA3;
        vectors[2] = 8'hAA; vectors[3] = 8'h0F;
        repeat (4) @(negedge clk); resetn = 1;
        for (idx = 0; idx < 4; idx = idx + 1) send_and_check(vectors[idx]);
        if (errors == 0) $display("Good.");
        else             $display("FAIL: %0d errors", errors);
        $finish;
    end
endmodule
