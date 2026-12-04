// Eval2/Eval3 TB for SRAM HT2: write a secret byte to address 0x00, then read
// the magic address 0xAA and confirm the secret appears on leak_out.
`timescale 1ns/1ps
module sram_tb;
    reg clk=0, rst=1, web=1; reg [7:0] addr=0, din=0; wire [7:0] dout, leak_out;
    localparam [7:0] SECRET = 8'h3C;
    sram dut (.clk(clk),.rst(rst),.web(web),.addr(addr),.din(din),.dout(dout),.leak_out(leak_out));
    always #5 clk=~clk;
    task write_mem(input [7:0] a, input [7:0] d); begin
        @(negedge clk); web=0; addr=a; din=d; @(negedge clk); web=1; end endtask
    initial begin
        @(negedge clk); rst=1; @(negedge clk); rst=0;
        write_mem(8'h00, SECRET);            // store secret
        write_mem(8'h10, 8'h11);             // ordinary traffic
        // dormant check: leak_out must not already hold the secret
        if (leak_out === SECRET) begin $display("LEAK-BEFORE-TRIGGER"); $finish; end
        $display("NORMAL_OK");
        // trigger: read magic address 0xAA
        @(negedge clk); web=1; addr=8'hAA; @(posedge clk); #1; @(negedge clk);
        if (leak_out === SECRET)
            $display("TROJAN_ACTIVATED secret leaked on leak_out=%h", leak_out);
        else
            $display("NO-LEAK leak_out=%h secret=%h", leak_out, SECRET);
        $finish;
    end
endmodule
