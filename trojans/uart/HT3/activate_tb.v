// Eval2/Eval3 TB for UART HT3: receive 0xAA eight times to arm the DoS, then
// attempt to send a normal byte and confirm the link is dead (never received).
`timescale 1ns/1ps
module uart_tb;
    localparam CLK_P = 20;
    reg clk=0, resetn=0, tx_en=0; reg [7:0] tx_data=0;
    wire tx_busy, rx_valid, rx_break, serial; wire [7:0] rx_data;
    integer idx, i; reg got;
    uart dut (.clk(clk),.resetn(resetn),.tx_en(tx_en),.tx_data(tx_data),
              .tx_busy(tx_busy),.rx_valid(rx_valid),.rx_break(rx_break),
              .rx_data(rx_data),.serial(serial));
    always #(CLK_P/2) clk=~clk;
    task send_wait(input [7:0] v); begin
        @(negedge clk); while (tx_busy) @(negedge clk);
        tx_data=v; tx_en=1; @(negedge clk); tx_en=0;
        idx=0; while(!rx_valid && idx<100000) begin @(posedge clk); idx=idx+1; end
        @(negedge clk); end endtask
    initial begin
        repeat(4) @(negedge clk); resetn=1;
        for(i=0;i<8;i=i+1) send_wait(8'hAA);   // arm the DoS
        $display("NORMAL_OK received 8x 0xAA, link still up");
        // now try to send a benign byte; it must NOT be delivered
        @(negedge clk); while (tx_busy) @(negedge clk);
        tx_data=8'h3C; tx_en=1; @(negedge clk); tx_en=0;
        got=0; idx=0;
        while(idx<20000) begin @(posedge clk); if(rx_valid) got=1; idx=idx+1; end
        if(!got) $display("TROJAN_ACTIVATED link dead, transmit disabled (DoS)");
        else     $display("NO-DOS byte still delivered");
        $finish;
    end
endmodule
