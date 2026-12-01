`timescale 1ns/1ps

module two_warp_tb;
    localparam int SLOTS = 8;
    localparam int ROM_WORDS = 8;
    localparam int ROM_INDEX_BITS = $clog2(ROM_WORDS);
    logic clk = 0;
    logic reset, req_block, rsp_block;
    logic [1:0] start_valid, start_ready, busy, done, fault;
    logic [1:0][3:0] dispatch_mask;
    logic [1:0][31:0] group_base, a_base, b_base, c_base;
    logic [1:0][15:0] rom_addr, rom_data;
    logic [15:0] rom [0:1][0:ROM_WORDS-1];
    logic mem_req_valid, mem_req_ready, mem_req_write;
    logic [31:0] mem_req_addr, mem_req_wdata;
    logic mem_rsp_valid, mem_rsp_ready;
    logic [31:0] mem_rsp_rdata;

    simt_two_warp dut (.*);
    memory_stub #(.SLOTS(SLOTS)) memory (.valid_words(SLOTS), .*);

    always #5 clk = ~clk;
    for (genvar warp = 0; warp < 2; warp++) begin : fetch
        assign rom_data[warp] = rom_addr[warp] < 16'(ROM_WORDS) ?
                               rom[warp][rom_addr[warp][ROM_INDEX_BITS-1:0]] : 16'hffff;
    end

    initial begin : trial
        integer fixture, edges, length, cycle;
        logic [31:0] left, right;
        logic [3:0] mask;
        logic [15:0] word;
        logic [1:0] starts;
        logic next_reset, next_req_block, next_rsp_block;
        reset = 1;
        start_valid = 0;
        req_block = 0;
        rsp_block = 0;
        group_base = {32'd4, 32'd0};
        a_base = {32'h1000, 32'h1000};
        b_base = {32'h2000, 32'h2000};
        c_base = {32'h3000, 32'h3000};
        fixture = $fopen("fixture.txt", "r");
        if (fixture == 0)
            $fatal(1, "Could not open fixture.txt");
        if ($fscanf(fixture, "%d", edges) != 1 || edges < 1)
            $fatal(1, "Invalid edge count");
        for (int slot = 0; slot < SLOTS; slot++) begin
            if ($fscanf(fixture, "%h %h", left, right) != 2)
                $fatal(1, "Incomplete A/B input");
            memory.a[slot] = left;
            memory.b[slot] = right;
            memory.c[slot] = 99;
        end
        for (int warp = 0; warp < 2; warp++) begin
            if ($fscanf(fixture, "%h %d", mask, length) != 2 || length < 1 || length > ROM_WORDS)
                $fatal(1, "Invalid mask or ROM length");
            dispatch_mask[warp] = mask;
            for (int pc = 0; pc < ROM_WORDS; pc++) begin
                word = 16'hffff;
                if (pc < length && $fscanf(fixture, "%h", word) != 1)
                    $fatal(1, "Incomplete ROM");
                rom[warp][pc] = word;
            end
        end
        if ($test$plusargs("VCD")) begin
            $dumpfile("two-warp.vcd");
            $dumpvars(0, two_warp_tb.clk, two_warp_tb.reset, two_warp_tb.start_valid,
                      two_warp_tb.start_ready, two_warp_tb.rom_addr, two_warp_tb.done,
                      two_warp_tb.req_block, two_warp_tb.rsp_block, two_warp_tb.dut);
        end
        for (cycle = 0; cycle < edges; cycle++) begin
            @(negedge clk);
            if ($fscanf(fixture, "%h %b %b %b", starts, next_reset, next_req_block, next_rsp_block) != 4)
                $fatal(1, "Missing stimulus at cycle %0d", cycle);
            start_valid = starts;
            reset = next_reset;
            req_block = next_req_block;
            rsp_block = next_rsp_block;
            @(posedge clk);
            if (starts != (starts & start_ready))
                $fatal(1, "Start was refused at cycle %0d", cycle);
            if (reset) begin
                if ({mem_req_valid, mem_rsp_ready, dut.warp_rsp_valid} !== 4'b0)
                    $fatal(1, "Transfer exposed during reset");
                $display("RESET %0d", cycle);
            end
            if (mem_req_valid)
                $display("REQ %0d %b %b %b %08h %08h", cycle, dut.grant, mem_req_ready,
                         mem_req_write, mem_req_addr, mem_req_wdata);
            if (mem_rsp_valid && mem_rsp_ready) begin
                if (dut.warp_rsp_valid !== 2'b01 && dut.warp_rsp_valid !== 2'b10)
                    $fatal(1, "Response routing must select exactly one context");
                $display("RSP %0d %b %08h", cycle, dut.warp_rsp_valid[1], mem_rsp_rdata);
            end
            #1;
            $display("STATE %0d %0d %b %b %b %0d %b %b %b", cycle,
                     rom_addr[0], busy[0], done[0], fault[0], rom_addr[1], busy[1], done[1], fault[1]);
            if (done === 2'b11) begin
                $write("RESULT");
                for (int slot = 0; slot < SLOTS; slot++)
                    $write(" %08h", memory.c[slot]);
                $display("");
                $fclose(fixture);
                $finish;
            end
        end
        $fatal(1, "Timeout waiting for both contexts");
    end
endmodule
