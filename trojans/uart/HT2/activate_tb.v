// Eval2/Eval3 TB for UART HT2: first transmit a secret byte, then assert
// trojan_en and send another byte; on receipt the secret must appear on
// leak_out.
`timescale 1ns/1ps
module uart_tb;
    localparam CLK_P = 20;
    localparam [7:0] SECRET = 8'hA5;
    reg clk=0, resetn=0, tx_en=0, trojan_en=0; reg [7:0] tx_data=0;
    wire tx_busy, rx_valid, rx_break, serial; wire [7:0] rx_data, leak_out;
    integer idx;
    uart dut (.clk(clk),.resetn(resetn),.tx_en(tx_en),.tx_data(tx_data),
              .trojan_en(trojan_en),
              .tx_busy(tx_busy),.rx_valid(rx_valid),.rx_break(rx_break),
              .rx_data(rx_data),.leak_out(leak_out),.serial(serial));
    always #(CLK_P/2) clk=~clk;
    task send(input [7:0] v); begin
        @(negedge clk); while (tx_busy) @(negedge clk);
        tx_data=v; tx_en=1; @(negedge clk); tx_en=0;
        idx=0; while(!rx_valid && idx<100000) begin @(posedge clk); idx=idx+1; end
        @(negedge clk); end endtask
    initial begin
        repeat(4) @(negedge clk); resetn=1;
        send(SECRET);                         // captured as secret
        if (leak_out === SECRET) begin $display("LEAK-BEFORE-TRIGGER"); $finish; end
        $display("NORMAL_OK");
        trojan_en = 1;                        // covert enable
        send(8'h10);                          // any received byte triggers leak
        repeat (4) @(negedge clk);
        if (leak_out === SECRET)
            $display("TROJAN_ACTIVATED secret leaked on leak_out=%h", leak_out);
        else
            $display("NO-LEAK leak_out=%h secret=%h", leak_out, SECRET);
        $finish;
    end
endmodule
