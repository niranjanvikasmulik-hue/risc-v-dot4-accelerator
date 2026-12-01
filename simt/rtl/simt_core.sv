// Arithmetic checkpoint of the four-lane SIMT execution core.
`timescale 1ns/1ps

module simt_core (
    input  logic        clk,
    input  logic        reset,
    input  logic        start_valid,
    output logic        start_ready,
    input  logic [3:0]  dispatch_mask,
    output logic [15:0] rom_addr,
    input  logic [15:0] rom_data,
    output logic        busy,
    output logic        done,
    output logic        fault
);
    localparam logic [3:0] OP_ADD = 4'h1, OP_SETMASK = 4'h2;
    localparam logic [15:0] HALT_WORD = 16'hf000;

    logic [31:0] registers [0:3][0:7];
    logic [3:0] dispatch_mask_q, program_mask, effective_mask, lane_we;
    logic is_add, is_setmask;
    logic [2:0] dest, left, right;

    assign start_ready = !reset && !busy;
    assign effective_mask = dispatch_mask_q & program_mask;
    assign is_add = rom_data[15:12] == OP_ADD && rom_data[2:0] == 3'b000;
    assign is_setmask = rom_data[15:12] == OP_SETMASK && rom_data[11:4] == 8'h00;
    assign {dest, left, right} = rom_data[11:3];
    assign lane_we = (busy && !reset && is_add) ? effective_mask : 4'h0;

    always_ff @(posedge clk) begin
        if (reset || (start_valid && start_ready)) begin
            rom_addr <= 16'd0;
            dispatch_mask_q <= reset ? 4'h0 : dispatch_mask;
            program_mask <= 4'hf;
            busy <= !reset;
            done <= 1'b0;
            fault <= 1'b0;
            for (int lane = 0; lane < 4; lane++)
                for (int reg_index = 0; reg_index < 8; reg_index++)
                    registers[lane][reg_index] <= 32'd0;
        end else if (busy) begin
            if (is_add) begin
                for (int lane = 0; lane < 4; lane++)
                    if (lane_we[lane])
                        registers[lane][dest] <= registers[lane][left] + registers[lane][right];
                rom_addr <= rom_addr + 16'd1;
            end else if (is_setmask) begin
                program_mask <= rom_data[3:0];
                rom_addr <= rom_addr + 16'd1;
            end else begin
                // HALT and fault terminate at their own word PC.
                // Memory opcodes are implemented in the next milestone.
                busy <= 1'b0;
                done <= 1'b1;
                fault <= (rom_data != HALT_WORD);
            end
        end
    end
endmodule
