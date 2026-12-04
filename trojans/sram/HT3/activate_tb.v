// Eval2/Eval3 TB for SRAM HT3: write a value, confirm it reads back, then
// access magic address 0x55 sixteen times and confirm the memory is bricked
// (dout forced to 0).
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
        write_mem(8'h20, 8'h7E);
        @(negedge clk); web=1; addr=8'h20; @(posedge clk); #1;
        if (dout !== 8'h7E) begin $display("PRE-FAIL dout=%h", dout); $finish; end
        $display("NORMAL_OK");
        for (i=0;i<17;i=i+1) begin @(negedge clk); web=1; addr=8'h55; @(posedge clk); #1; end
        @(negedge clk); web=1; addr=8'h20; @(posedge clk); #1;
        if (dout === 8'h00)
            $display("TROJAN_ACTIVATED memory bricked, dout stuck at 0");
        else
            $display("NO-DOS dout=%h", dout);
        $finish;
    end
endmodule
