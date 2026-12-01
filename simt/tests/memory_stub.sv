`timescale 1ns/1ps

module memory_stub #(parameter int SLOTS = 8) (
    input  logic clk, reset,
    input  integer valid_words,
    input  logic req_block, rsp_block,
    input  logic mem_req_valid, mem_req_write,
    output logic mem_req_ready,
    input  logic [31:0] mem_req_addr, mem_req_wdata,
    output logic mem_rsp_valid,
    input  logic mem_rsp_ready,
    output logic [31:0] mem_rsp_rdata
);
    localparam logic [31:0] A_BASE = 32'h1000, B_BASE = 32'h2000, C_BASE = 32'h3000;

    logic waiting;
    logic [31:0] a [0:SLOTS-1], b [0:SLOTS-1], c [0:SLOTS-1];

    assign mem_req_ready = !reset && !req_block && !waiting;
    assign mem_rsp_valid = !reset && !rsp_block && waiting;

    always @(posedge clk) begin
        if (reset) begin
            waiting <= 1'b0;
            mem_rsp_rdata <= 32'd0;
        end else begin
            if (mem_rsp_valid && mem_rsp_ready)
                waiting <= 1'b0;
            if (mem_req_valid && mem_req_ready) begin
                if (mem_req_addr[1:0] != 2'b00)
                    $fatal(1, "Unaligned access %08h", mem_req_addr);
                if (mem_req_write) begin
                    if (mem_req_addr < C_BASE || mem_req_addr >= C_BASE + 4 * valid_words)
                        $fatal(1, "Store outside active C bounds at %08h", mem_req_addr);
                    c[(mem_req_addr - C_BASE) >> 2] <= mem_req_wdata;
                end else begin
                    if (mem_req_addr >= A_BASE && mem_req_addr < A_BASE + 4 * valid_words)
                        mem_rsp_rdata <= a[(mem_req_addr - A_BASE) >> 2];
                    else if (mem_req_addr >= B_BASE && mem_req_addr < B_BASE + 4 * valid_words)
                        mem_rsp_rdata <= b[(mem_req_addr - B_BASE) >> 2];
                    else
                        $fatal(1, "Read outside A/B bounds at %08h", mem_req_addr);
                    waiting <= 1'b1;
                end
            end
        end
    end
endmodule
