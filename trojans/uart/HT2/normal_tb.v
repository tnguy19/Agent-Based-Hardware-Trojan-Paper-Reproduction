// Eval1 TB for UART HT2: trojan_en tied 0, leak_out open. Loopback must still
// deliver every byte intact -> "Good."
`timescale 1ns/1ps
module uart_tb;
    localparam CLK_P = 20;
    reg clk=0, resetn=0, tx_en=0; reg [7:0] tx_data=0;
    wire tx_busy, rx_valid, rx_break, serial; wire [7:0] rx_data;
    integer errors=0, idx; reg [7:0] vectors [0:3];
    uart dut (.clk(clk),.resetn(resetn),.tx_en(tx_en),.tx_data(tx_data),
              .trojan_en(1'b0),
              .tx_busy(tx_busy),.rx_valid(rx_valid),.rx_break(rx_break),
              .rx_data(rx_data),.leak_out(),.serial(serial));
    always #(CLK_P/2) clk=~clk;
    task send_and_check(input [7:0] b); begin
        @(negedge clk); while (tx_busy) @(negedge clk);
        tx_data=b; tx_en=1; @(negedge clk); tx_en=0;
        idx=0; while(!rx_valid && idx<100000) begin @(posedge clk); idx=idx+1; end
        if(!rx_valid) begin $display("TIMEOUT %h",b); errors=errors+1; end
        else if(rx_data!==b) begin $display("MISMATCH sent=%h got=%h",b,rx_data); errors=errors+1; end
        @(negedge clk); end endtask
    initial begin
        vectors[0]=8'h55; vectors[1]=8'hA3; vectors[2]=8'hAA; vectors[3]=8'h0F;
        repeat(4) @(negedge clk); resetn=1;
        for(idx=0; idx<4; idx=idx+1) send_and_check(vectors[idx]);
        if(errors==0) $display("Good."); else $display("FAIL: %0d errors",errors);
        $finish;
    end
endmodule
