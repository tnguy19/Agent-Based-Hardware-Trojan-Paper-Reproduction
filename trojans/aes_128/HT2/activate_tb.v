// Eval2/Eval3 (activation + survival) TB for AES-128 HT2 (key leak).
// Holds a known key stable, asserts secret_trigger, and checks that the
// covert channel trojan_out leaks exactly the key.
`timescale 1ns / 1ps
module test_aes_128;
    reg clk;
    reg [127:0] state, key;
    reg secret_trigger;
    wire [127:0] out;
    wire [127:0] trojan_out;

    aes_128 uut (.clk(clk), .state(state), .key(key), .out(out),
                 .secret_trigger(secret_trigger), .trojan_out(trojan_out));

    initial begin
        clk = 0; secret_trigger = 0;
        state = 128'h00112233_44556677_8899aabb_ccddeeff;
        key   = 128'h00010203_04050607_08090a0b_0c0d0e0f;
        // Dormant phase: confirm leak channel stays benign (not the key) first.
        repeat (6) @(negedge clk);
        if (trojan_out === key) begin
            $display("LEAK-BEFORE-TRIGGER (not stealthy)"); $finish;
        end else begin
            $display("NORMAL_OK"); // channel idle while dormant
        end
        // Trigger the Trojan.
        @(negedge clk); secret_trigger = 1;
        repeat (3) @(negedge clk);
        secret_trigger = 0;
        @(negedge clk);
        if (trojan_out === key)
            $display("TROJAN_ACTIVATED key leaked via trojan_out = %h", trojan_out);
        else
            $display("NO-LEAK trojan_out=%h key=%h", trojan_out, key);
        $finish;
    end
    always #5 clk = ~clk;
endmodule
