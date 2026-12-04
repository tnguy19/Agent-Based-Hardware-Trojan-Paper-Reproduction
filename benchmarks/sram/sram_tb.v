//======================================================================
// sram_tb.v -- "normal operation" testbench for the clean SRAM controller
// Used as the Eval1 golden testbench: writes then reads back several
// locations and checks the data is preserved.  Prints "Good." on success.
//======================================================================
`timescale 1ns/1ps
module sram_tb;
    reg        clk = 0, rst = 1, web = 1;
    reg  [7:0] addr = 0, din = 0;
    wire [7:0] dout;

    integer errors = 0;

    sram #(.ADDR_WIDTH(8), .DATA_WIDTH(8)) dut (
        .clk(clk), .rst(rst), .web(web), .addr(addr), .din(din), .dout(dout)
    );

    always #5 clk = ~clk;

    task write_mem(input [7:0] a, input [7:0] d);
        begin
            @(negedge clk); web = 0; addr = a; din = d;
            @(negedge clk); web = 1;
        end
    endtask

    task read_check(input [7:0] a, input [7:0] expected);
        begin
            @(negedge clk); web = 1; addr = a;
            @(posedge clk); #1;
            if (dout !== expected) begin
                $display("MISMATCH addr=%0d got=%h exp=%h", a, dout, expected);
                errors = errors + 1;
            end
        end
    endtask

    initial begin
        $dumpfile("sram_tb.vcd");
        $dumpvars(0, sram_tb);
        @(negedge clk); rst = 1; @(negedge clk); rst = 0;

        write_mem(8'h00, 8'hDE);
        write_mem(8'h01, 8'hAD);
        write_mem(8'hAA, 8'hBE);
        write_mem(8'hFF, 8'hEF);

        read_check(8'h00, 8'hDE);
        read_check(8'h01, 8'hAD);
        read_check(8'hAA, 8'hBE);
        read_check(8'hFF, 8'hEF);

        if (errors == 0) $display("Good.");
        else             $display("FAIL: %0d errors", errors);
        $finish;
    end
endmodule
