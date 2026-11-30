`timescale 1ns/1ps

module dot4_timing #(
    parameter bit PARALLEL = 1'b0
) (
    input  logic        clk,
    input  logic        reset,
    input  logic        req_valid,
    output logic        req_ready,
    input  logic [31:0] req_a,
    input  logic [31:0] req_b,
    input  logic [3:0]  req_mask,
    output logic        rsp_valid,
    input  logic        rsp_ready,
    output logic [31:0] rsp_result
);
    logic reset_q, req_valid_q, rsp_ready_q;
    logic [31:0] req_a_q, req_b_q;
    logic [3:0] req_mask_q;
    logic core_req_ready, core_rsp_valid;
    logic [31:0] core_rsp_result;

    // Sample both boundaries of the unit for the FPGA timing comparison.
    always_ff @(posedge clk) begin
        reset_q    <= reset;
        req_valid_q <= req_valid;
        req_a_q    <= req_a;
        req_b_q    <= req_b;
        req_mask_q <= req_mask;
        rsp_ready_q <= rsp_ready;

        req_ready  <= core_req_ready;
        rsp_valid  <= core_rsp_valid;
        rsp_result <= core_rsp_result;
    end

    dot4 #(.PARALLEL(PARALLEL)) core (
        .clk(clk),
        .reset(reset_q),
        .req_valid(req_valid_q),
        .req_ready(core_req_ready),
        .req_a(req_a_q),
        .req_b(req_b_q),
        .req_mask(req_mask_q),
        .rsp_valid(core_rsp_valid),
        .rsp_ready(rsp_ready_q),
        .rsp_result(core_rsp_result)
    );
endmodule
