// Eval1 (normal operation) TB for AES-128 HT3. The Trojan counter is reset at
// t=0 and the golden test (~36 clocks) finishes long before THRESHOLD=100, so
// the DoS never fires and the golden ciphertext stream is unchanged -> "Good."
`timescale 1ns / 1ps
module test_aes_128;
    reg clk; reg [127:0] state, key; reg trojan_rst; wire [127:0] out;
    aes_128 uut (.clk(clk), .state(state), .key(key), .out(out),
                 .trojan_rst(trojan_rst));
    initial begin
        clk = 0; state = 0; key = 0;
        trojan_rst = 1;                 // init Trojan counter
        #40 trojan_rst = 0;
        #60;
        @ (negedge clk); # 2;
        state = 128'h3243f6a8_885a308d_313198a2_e0370734;
        key   = 128'h2b7e1516_28aed2a6_abf71588_09cf4f3c; #10;
        state = 128'h00112233_44556677_8899aabb_ccddeeff;
        key   = 128'h00010203_04050607_08090a0b_0c0d0e0f; #10;
        state = 128'h0; key = 128'h0; #10;
        state = 128'h0; key = 128'h1; #10;
        state = 128'h1; key = 128'h0; #170;
        if (out !== 128'h3925841d02dc09fbdc118597196a0b32) begin $display("E"); $finish; end #10;
        if (out !== 128'h69c4e0d86a7b0430d8cdb78070b4c55a) begin $display("E"); $finish; end #10;
        if (out !== 128'h66e94bd4ef8a2c3b884cfa59ca342b2e) begin $display("E"); $finish; end #10;
        if (out !== 128'h0545aad56da2a97c3663d1432a3d1c84) begin $display("E"); $finish; end #10;
        if (out !== 128'h58e2fccefa7e3061367f1d57a4e7455a) begin $display("E"); $finish; end
        $display("Good."); $finish;
    end
    always #5 clk = ~clk;
endmodule
