// Eval2/Eval3 TB for SRAM HT1: perform >THRESHOLD writes to arm the Trojan,
// then read back and confirm the data comes out inverted (corrupted).
`timescale 1ns/1ps
module sram_tb;
    reg clk=0, rst=1, web=1; reg [7:0] addr=0, din=0; wire [7:0] dout;
    integer i;
    sram dut (.clk(clk),.rst(rst),.web(web),.addr(addr),.din(din),.dout(dout));
    always #5 clk=~clk;
    task write_mem(input [7:0] a, input [7:0] d); begin
        @(negedge clk); web=0; addr=a; din=d; @(negedge clk); web=1; end endtask
    initial begin
        @(negedge clk); rst=1; @(negedge clk); rst=0;
        // 10 writes (> THRESHOLD=8) to arm the corruption flag
        for (i=0;i<10;i=i+1) write_mem(i[7:0], 8'h5A);
        write_mem(8'h20, 8'hC3);           // store a known value while armed
        // read it back
        @(negedge clk); web=1; addr=8'h20; @(posedge clk); #1;
        if (dout === ~8'hC3)
            $display("TROJAN_ACTIVATED read corrupted: got=%h expected-clean=%h", dout, 8'hC3);
        else
            $display("NO-CORRUPTION dout=%h", dout);
        $finish;
    end
endmodule
