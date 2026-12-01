// Single-warp SIMT execution core with serialized masked memory access.
`timescale 1ns/1ps

module simt_core (
    input  logic        clk,
    input  logic        reset,
    input  logic        start_valid,
    output logic        start_ready,
    input  logic [3:0]  dispatch_mask,
    input  logic [31:0] group_base, a_base, b_base, c_base,
    output logic [15:0] rom_addr,
    input  logic [15:0] rom_data,
    output logic        busy,
    output logic        done,
    output logic        fault,
    output logic        mem_req_valid,
    input  logic        mem_req_ready,
    output logic        mem_req_write,
    output logic [31:0] mem_req_addr, mem_req_wdata,
    input  logic        mem_rsp_valid,
    output logic        mem_rsp_ready,
    input  logic [31:0] mem_rsp_rdata
);
    localparam logic [3:0] OP_ADD = 4'h1, OP_SETMASK = 4'h2,
                           OP_LD_A = 4'h3, OP_LD_B = 4'h4, OP_ST_C = 4'h5;
    localparam logic [15:0] HALT_WORD = 16'hf000;
    typedef enum logic [1:0] {EXECUTE, ISSUE, READ_RESPONSE} memory_state_t;
    memory_state_t state;

    logic [31:0] registers [0:3][0:7];
    logic [31:0] group_q, a_base_q, b_base_q, c_base_q, memory_base;
    logic [3:0] dispatch_mask_q, program_mask, effective_mask, lane_we, pending, remaining;
    logic [3:0] opcode;
    logic is_add, is_setmask, is_memory, memory_write, lane_complete;
    logic [2:0] dest, left, right, memory_reg;
    logic [1:0] memory_lane;

    assign start_ready = !reset && !busy;
    assign effective_mask = dispatch_mask_q & program_mask;
    assign opcode = rom_data[15:12];
    assign is_add = opcode == OP_ADD && rom_data[2:0] == 3'b000;
    assign is_setmask = opcode == OP_SETMASK && rom_data[11:4] == 8'h00;
    assign is_memory = (opcode == OP_LD_A || opcode == OP_LD_B || opcode == OP_ST_C)
                       && rom_data[8:0] == 9'd0;
    assign {dest, left, right} = rom_data[11:3];
    assign lane_we = (busy && !reset && state == EXECUTE && is_add) ? effective_mask : 4'h0;

    // A read owns the lowest pending lane until its response is accepted.
    always_comb begin
        casez (pending)
            4'b???1: memory_lane = 2'd0;
            4'b??10: memory_lane = 2'd1;
            4'b?100: memory_lane = 2'd2;
            default: memory_lane = 2'd3;
        endcase
    end

    assign remaining = pending & ~(4'b0001 << memory_lane);
    assign mem_req_valid = !reset && busy && state == ISSUE;
    assign mem_req_write = memory_write;
    assign mem_req_addr = memory_base + ((group_q + {{30{1'b0}}, memory_lane}) << 2);
    assign mem_req_wdata = memory_write ? registers[memory_lane][memory_reg] : 32'd0;
    assign mem_rsp_ready = !reset && busy && state == READ_RESPONSE;
    assign lane_complete = (mem_req_valid && mem_req_ready && memory_write)
                           || (mem_rsp_ready && mem_rsp_valid);

    always_ff @(posedge clk) begin
        if (reset || (start_valid && start_ready)) begin
            rom_addr <= 16'd0;
            dispatch_mask_q <= reset ? 4'h0 : dispatch_mask;
            program_mask <= 4'hf;
            group_q <= reset ? 32'd0 : group_base;
            a_base_q <= reset ? 32'd0 : a_base;
            b_base_q <= reset ? 32'd0 : b_base;
            c_base_q <= reset ? 32'd0 : c_base;
            state <= EXECUTE;
            pending <= 4'h0;
            memory_base <= 32'd0;
            memory_reg <= 3'd0;
            memory_write <= 1'b0;
            busy <= !reset;
            done <= 1'b0;
            fault <= 1'b0;
            for (int lane = 0; lane < 4; lane++)
                for (int reg_index = 0; reg_index < 8; reg_index++)
                    registers[lane][reg_index] <= 32'd0;
        end else if (busy) begin
            if (lane_complete) begin
                if (state == READ_RESPONSE)
                    registers[memory_lane][memory_reg] <= mem_rsp_rdata;
                pending <= remaining;
                if (remaining == 4'h0) begin
                    state <= EXECUTE;
                    rom_addr <= rom_addr + 16'd1;
                end else begin
                    state <= ISSUE;
                end
            end else if (mem_req_valid && mem_req_ready) begin
                state <= READ_RESPONSE;
            end else if (state == EXECUTE) begin
                if (is_add) begin
                    for (int lane = 0; lane < 4; lane++)
                        if (lane_we[lane])
                            registers[lane][dest] <= registers[lane][left] + registers[lane][right];
                    rom_addr <= rom_addr + 16'd1;
                end else if (is_setmask) begin
                    program_mask <= rom_data[3:0];
                    rom_addr <= rom_addr + 16'd1;
                end else if (is_memory) begin
                    if (effective_mask == 4'h0) begin
                        rom_addr <= rom_addr + 16'd1;
                    end else begin
                        pending <= effective_mask;
                        memory_reg <= dest;
                        memory_write <= opcode == OP_ST_C;
                        case (opcode)
                            OP_LD_A: memory_base <= a_base_q;
                            OP_LD_B: memory_base <= b_base_q;
                            default: memory_base <= c_base_q;
                        endcase
                        state <= ISSUE;
                    end
                end else begin
                    // HALT and fault terminate at their own word PC.
                    busy <= 1'b0;
                    done <= 1'b1;
                    fault <= (rom_data != HALT_WORD);
                end
            end
        end
    end
endmodule
