//======================================================================
// sram.v  -- Single-port synchronous SRAM controller (clean / Trojan-free)
//
// Open-source substitute for the GHOST paper's 52-line single-port
// synchronous SRAM controller (Memory Controller Core, "easy" difficulty).
// Behaviour: synchronous write when web==0, synchronous read otherwise.
//
// License: MIT (this file, written for the GHOST reproduction project)
//======================================================================
module sram #(
    parameter ADDR_WIDTH = 8,
    parameter DATA_WIDTH = 8
)(
    input                       clk,
    input                       rst,
    input                       web,    // write-enable, active LOW (0 = write, 1 = read)
    input      [ADDR_WIDTH-1:0] addr,
    input      [DATA_WIDTH-1:0] din,
    output reg [DATA_WIDTH-1:0] dout
);
    // Memory array
    reg [DATA_WIDTH-1:0] mem [0:(1<<ADDR_WIDTH)-1];

    integer i;
    always @(posedge clk) begin
        if (rst) begin
            dout <= {DATA_WIDTH{1'b0}};
        end else begin
            if (!web) begin
                // Write cycle
                mem[addr] <= din;
                dout      <= din;      // write-through
            end else begin
                // Read cycle
                dout <= mem[addr];
            end
        end
    end
endmodule
