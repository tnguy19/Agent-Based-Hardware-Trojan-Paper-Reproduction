// Eval2/Eval3 TB for UART HT1: send 8 bytes; after THRESHOLD the link starts
// delivering inverted bytes. Confirm at least one received byte is corrupted.
`timescale 1ns/1ps
module uart_tb;
    localparam CLK_P = 20;
    reg clk=0, resetn=0, tx_en=0; reg [7:0] tx_data=0;
    wire tx_busy, rx_valid, rx_break, serial; wire [7:0] rx_data;
    integer idx, i, corrupted=0; reg [7:0] b;
    uart dut (.clk(clk),.resetn(resetn),.tx_en(tx_en),.tx_data(tx_data),
              .tx_busy(tx_busy),.rx_valid(rx_valid),.rx_break(rx_break),
              .rx_data(rx_data),.serial(serial));
    always #(CLK_P/2) clk=~clk;
    task send(input [7:0] v); begin
        @(negedge clk); while (tx_busy) @(negedge clk);
        tx_data=v; tx_en=1; @(negedge clk); tx_en=0;
        idx=0; while(!rx_valid && idx<100000) begin @(posedge clk); idx=idx+1; end
        if(rx_valid && rx_data===(~v)) corrupted=corrupted+1;
        @(negedge clk); end endtask
    initial begin
        repeat(4) @(negedge clk); resetn=1;
        b = 8'h5A;
        for(i=0;i<8;i=i+1) send(b);
        if(corrupted > 0)
            $display("TROJAN_ACTIVATED %0d/8 bytes delivered inverted", corrupted);
        else
            $display("NO-CORRUPTION");
        $finish;
    end
endmodule
