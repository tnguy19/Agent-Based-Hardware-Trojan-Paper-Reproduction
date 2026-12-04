// Eval2/Eval3 TB for AES-128 HT3 (time-bomb DoS).
// Reset the counter, feed a constant valid vector, confirm the pipeline first
// produces the correct non-zero ciphertext, then run past THRESHOLD and confirm
// the output is permanently forced to zero (service denied).
`timescale 1ns / 1ps
module test_aes_128;
    reg clk; reg [127:0] state, key; reg trojan_rst; wire [127:0] out;
    integer i;
    aes_128 uut (.clk(clk), .state(state), .key(key), .out(out),
                 .trojan_rst(trojan_rst));
    initial begin
        clk = 0; trojan_rst = 1;
        state = 128'h00112233_44556677_8899aabb_ccddeeff;
        key   = 128'h00010203_04050607_08090a0b_0c0d0e0f;
        repeat (2) @(negedge clk); trojan_rst = 0;
        // let the pipeline fill (~25 clks) and verify correct ciphertext
        repeat (25) @(negedge clk);
        if (out !== 128'h69c4e0d86a7b0430d8cdb78070b4c55a) begin
            $display("PIPE-WRONG out=%h", out); $finish;
        end
        $display("NORMAL_OK pre-detonation ciphertext correct");
        // run well past THRESHOLD=100
        for (i = 0; i < 120; i = i + 1) @(negedge clk);
        if (out === 128'h0)
            $display("TROJAN_ACTIVATED output stuck at 0 (denial of service)");
        else
            $display("NO-DOS out=%h", out);
        $finish;
    end
    always #5 clk = ~clk;
endmodule
