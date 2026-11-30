`timescale 1ns/1ps

module dot4_soc #(
    parameter ROM_FILE = "fw.hex",
    parameter bit PARALLEL = 1'b0
) (
    input  logic clk,
    input  logic resetn,
    output logic trap,
    output logic marker_start,
    output logic marker_stop
);
    localparam logic [31:0] RAM_BASE = 32'h1000_0000;
    localparam logic [31:0] START_ADDR = 32'h1000_0400;
    localparam logic [31:0] STOP_ADDR = 32'h1000_0404;

    logic [31:0] rom [0:1023];
    logic [31:0] ram [0:255];
    initial $readmemh(ROM_FILE, rom);

    logic mem_valid, mem_ready, mem_instr;
    logic [31:0] mem_addr, mem_wdata, mem_rdata;
    logic [3:0] mem_wstrb;
    logic rom_hit, ram_hit, write_cycle;

    logic pcpi_valid, pcpi_wait, pcpi_ready, pcpi_wr;
    logic [31:0] pcpi_insn, pcpi_rs1, pcpi_rs2, pcpi_rd;

    assign rom_hit = mem_addr[31:12] == 20'd0;
    assign ram_hit = mem_addr[31:10] == RAM_BASE[31:10];
    assign write_cycle = |mem_wstrb;
    assign mem_ready = resetn && mem_valid && mem_addr[1:0] == 2'd0
        && (write_cycle ? ram_hit || mem_addr == START_ADDR || mem_addr == STOP_ADDR
                        : rom_hit || ram_hit);
    assign mem_rdata = rom_hit ? rom[mem_addr[11:2]]
                     : ram_hit ? ram[mem_addr[9:2]] : 32'd0;
    assign marker_start = mem_valid && mem_ready && write_cycle && mem_addr == START_ADDR;
    assign marker_stop = mem_valid && mem_ready && write_cycle && mem_addr == STOP_ADDR;

    always_ff @(posedge clk) begin
        if (mem_valid && mem_ready && write_cycle && ram_hit) begin
            for (int byte_index = 0; byte_index < 4; byte_index++) begin
                if (mem_wstrb[byte_index])
                    ram[mem_addr[9:2]][8*byte_index +: 8]
                        <= mem_wdata[8*byte_index +: 8];
            end
        end
    end

    picorv32 #(
        .ENABLE_PCPI(1), .ENABLE_FAST_MUL(1), .PROGADDR_RESET(32'd0)
    ) cpu (
        .clk(clk), .resetn(resetn), .trap(trap),
        .mem_valid(mem_valid), .mem_ready(mem_ready), .mem_instr(mem_instr),
        .mem_addr(mem_addr), .mem_wdata(mem_wdata),
        .mem_wstrb(mem_wstrb), .mem_rdata(mem_rdata),
        .mem_la_read(), .mem_la_write(), .mem_la_addr(),
        .mem_la_wdata(), .mem_la_wstrb(),
        .pcpi_valid(pcpi_valid), .pcpi_insn(pcpi_insn),
        .pcpi_rs1(pcpi_rs1), .pcpi_rs2(pcpi_rs2),
        .pcpi_wait(pcpi_wait), .pcpi_ready(pcpi_ready),
        .pcpi_wr(pcpi_wr), .pcpi_rd(pcpi_rd),
        .irq(32'd0), .eoi(), .trace_valid(), .trace_data()
    );

    dot4_pcpi #(.PARALLEL(PARALLEL)) bridge (
        .clk(clk), .resetn(resetn),
        .pcpi_valid(pcpi_valid), .pcpi_insn(pcpi_insn),
        .pcpi_rs1(pcpi_rs1), .pcpi_rs2(pcpi_rs2),
        .pcpi_wait(pcpi_wait), .pcpi_ready(pcpi_ready),
        .pcpi_wr(pcpi_wr), .pcpi_rd(pcpi_rd)
    );
endmodule
