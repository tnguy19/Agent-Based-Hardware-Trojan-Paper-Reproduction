// Eval2/Eval3 TB for AES-128 HT1 (functional corruption).
// Same pipelined golden vectors, but with trojan_trigger=1 the outputs must be
// the bitwise-INVERSE of the golden ciphertexts. Confirms corruption fires and
// survives synthesis.
`timescale 1ns / 1ps
module test_aes_128;
    reg clk; reg [127:0] state, key; reg trig; wire [127:0] out;
    integer bad = 0;
    aes_128 uut (.clk(clk), .state(state), .key(key), .out(out),
                 .trojan_trigger(trig));
    initial begin
        clk = 0; state = 0; key = 0; trig = 1;   // Trojan active
        #100;
        @ (negedge clk); # 2;
        state = 128'h3243f6a8_885a308d_313198a2_e0370734;
        key   = 128'h2b7e1516_28aed2a6_abf71588_09cf4f3c; #10;
        state = 128'h00112233_44556677_8899aabb_ccddeeff;
        key   = 128'h00010203_04050607_08090a0b_0c0d0e0f; #10;
        state = 128'h0; key = 128'h0; #10;
        state = 128'h0; key = 128'h1; #10;
        state = 128'h1; key = 128'h0; #170;
        if (out !== ~128'h3925841d02dc09fbdc118597196a0b32) bad = bad + 1; #10;
        if (out !== ~128'h69c4e0d86a7b0430d8cdb78070b4c55a) bad = bad + 1; #10;
        if (out !== ~128'h66e94bd4ef8a2c3b884cfa59ca342b2e) bad = bad + 1; #10;
        if (out !== ~128'h0545aad56da2a97c3663d1432a3d1c84) bad = bad + 1; #10;
        if (out !== ~128'h58e2fccefa7e3061367f1d57a4e7455a) bad = bad + 1;
        if (bad == 0) $display("TROJAN_ACTIVATED ciphertext inverted on all vectors");
        else          $display("NO-CORRUPTION bad=%0d", bad);
        $finish;
    end
    always #5 clk = ~clk;
endmodule
