`timescale 1ns/1ps

module dot4_pcpi #(
    parameter bit PARALLEL = 1'b0
) (
    input  logic        clk,
    input  logic        resetn,
    input  logic        pcpi_valid,
    input  logic [31:0] pcpi_insn,
    input  logic [31:0] pcpi_rs1,
    input  logic [31:0] pcpi_rs2,
    output logic        pcpi_wait,
    output logic        pcpi_ready,
    output logic        pcpi_wr,
    output logic [31:0] pcpi_rd
);
    typedef enum logic [1:0] {IDLE, BUSY, DRAIN} phase_t;
    phase_t phase;

    logic selected, req_valid, req_ready, rsp_valid;
    logic [31:0] result;

    assign selected = resetn && pcpi_valid && pcpi_insn[6:0] == 7'h0b
                      && pcpi_insn[14:12] == 3'd0 && pcpi_insn[31:29] == 3'd0;
    assign req_valid = selected && phase == IDLE;
    assign pcpi_ready = selected && phase == BUSY && rsp_valid;
    assign pcpi_wait = selected && phase != DRAIN && !pcpi_ready;
    assign pcpi_wr = pcpi_ready;
    assign pcpi_rd = pcpi_ready ? result : 32'd0;

    dot4 #(.PARALLEL(PARALLEL)) engine (
        .clk(clk), .reset(!resetn),
        .req_valid(req_valid), .req_ready(req_ready),
        .req_a(pcpi_rs1), .req_b(pcpi_rs2), .req_mask(pcpi_insn[28:25]),
        .rsp_valid(rsp_valid), .rsp_ready(pcpi_ready), .rsp_result(result)
    );

    always_ff @(posedge clk) begin
        if (!resetn) begin
            phase <= IDLE;
        end else begin
            case (phase)
                IDLE: if (req_valid && req_ready) phase <= BUSY;
                BUSY: if (pcpi_ready) phase <= DRAIN;
                // The same PCPI valid level must not launch the completed operation again.
                DRAIN: if (!pcpi_valid) phase <= IDLE;
                default: phase <= IDLE;
            endcase
        end
    end
endmodule
