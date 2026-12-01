// Two independent four-lane contexts sharing one ready/valid data port.
`timescale 1ns/1ps

module simt_two_warp (
    input  logic                 clk, reset,
    input  logic [1:0]           start_valid,
    output logic [1:0]           start_ready,
    input  logic [1:0][3:0]      dispatch_mask,
    input  logic [1:0][31:0]     group_base, a_base, b_base, c_base,
    output logic [1:0][15:0]     rom_addr,
    input  logic [1:0][15:0]     rom_data,
    output logic [1:0]           busy, done, fault,
    output logic                 mem_req_valid, mem_req_write,
    input  logic                 mem_req_ready,
    output logic [31:0]          mem_req_addr, mem_req_wdata,
    input  logic                 mem_rsp_valid,
    output logic                 mem_rsp_ready,
    input  logic [31:0]          mem_rsp_rdata
);
    logic [1:0]       warp_req_valid, warp_req_ready, warp_req_write;
    logic [1:0][31:0] warp_req_addr, warp_req_wdata;
    logic [1:0]       warp_rsp_valid, warp_rsp_ready;
    logic             prefer, held, held_owner, grant, read_pending, read_owner;

    for (genvar warp = 0; warp < 2; warp++) begin : context_core
        simt_core core (
            .clk(clk), .reset(reset), .start_valid(start_valid[warp]), .start_ready(start_ready[warp]),
            .dispatch_mask(dispatch_mask[warp]), .group_base(group_base[warp]),
            .a_base(a_base[warp]), .b_base(b_base[warp]), .c_base(c_base[warp]),
            .rom_addr(rom_addr[warp]), .rom_data(rom_data[warp]),
            .busy(busy[warp]), .done(done[warp]), .fault(fault[warp]),
            .mem_req_valid(warp_req_valid[warp]), .mem_req_ready(warp_req_ready[warp]),
            .mem_req_write(warp_req_write[warp]), .mem_req_addr(warp_req_addr[warp]),
            .mem_req_wdata(warp_req_wdata[warp]), .mem_rsp_valid(warp_rsp_valid[warp]),
            .mem_rsp_ready(warp_rsp_ready[warp]), .mem_rsp_rdata(mem_rsp_rdata)
        );
    end

    // Keep the first presented payload stable if the backend is stalled.
    assign grant = held ? held_owner : (warp_req_valid[prefer] ? prefer : ~prefer);
    assign mem_req_valid = !reset && !read_pending && warp_req_valid[grant];
    assign mem_req_write = warp_req_write[grant];
    assign mem_req_addr = warp_req_addr[grant];
    assign mem_req_wdata = warp_req_wdata[grant];
    assign warp_req_ready = mem_req_valid && mem_req_ready ? (2'b01 << grant) : 2'b00;

    // Route by the accepted read's owner, independent of later requests.
    assign warp_rsp_valid = !reset && read_pending && mem_rsp_valid ? (2'b01 << read_owner) : 2'b00;
    assign mem_rsp_ready = !reset && read_pending && warp_rsp_ready[read_owner];

    always_ff @(posedge clk) begin
        if (reset) begin
            prefer <= 1'b0;
            held <= 1'b0;
            held_owner <= 1'b0;
            read_pending <= 1'b0;
            read_owner <= 1'b0;
        end else begin
            if (mem_req_valid) begin
                held <= !mem_req_ready;
                if (mem_req_ready) begin
                    prefer <= ~grant;
                    if (!mem_req_write) begin
                        read_pending <= 1'b1;
                        read_owner <= grant;
                    end
                end else begin
                    held_owner <= grant;
                end
            end
            if (mem_rsp_valid && mem_rsp_ready)
                read_pending <= 1'b0;
        end
    end
endmodule
