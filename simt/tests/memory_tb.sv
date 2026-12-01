`timescale 1ns/1ps

module memory_tb #(parameter int SLOTS = 8);
    logic clk = 0;
    always #5 clk = ~clk;

    logic reset = 1, start_valid = 0, start_ready, busy, done, fault;
    logic [3:0] dispatch_mask = 0;
    logic [31:0] group_base = 0, a_base = 'h1000, b_base = 'h2000, c_base = 'h3000;
    logic [15:0] rom_addr, rom_data;
    logic mem_req_valid, mem_req_ready, mem_req_write, mem_rsp_valid, mem_rsp_ready;
    logic [31:0] mem_req_addr, mem_req_wdata, mem_rsp_rdata;
    logic [15:0] rom [0:15];
    logic [15:0] sampled_pc;
    logic [3:0] sampled_lane_writes;
    bit measure;
    logic [31:0] a_word, b_word;
    integer valid_words, rom_length, group_count, input_file;
    integer group_id = -1, cycle = 0, trace_group;

    simt_core dut (.*);
    memory_stub #(.SLOTS(SLOTS)) memory (.req_block(1'b0), .rsp_block(1'b0), .*);
    assign rom_data = rom_addr < rom_length ? rom[rom_addr[3:0]] : 16'h0000;

    always @(posedge clk) begin
        cycle = cycle + 1;
        if (measure && !reset && start_valid && start_ready)
            $display("START %0d %0d %0d %h", group_id, cycle, group_base, dispatch_mask);
        if (mem_req_valid && mem_req_ready)
            $display("REQ %0d %0d %0d %0d %08h %08h", group_id, cycle, rom_addr,
                     mem_req_write, mem_req_addr, mem_req_wdata);
        if (mem_rsp_valid && mem_rsp_ready)
            $display("RSP %0d %0d %0d %08h", group_id, cycle, rom_addr, mem_rsp_rdata);
        if (!reset && busy) begin
            sampled_pc = rom_addr;
            sampled_lane_writes = dut.lane_we;
            #1;
            if (rom_addr != sampled_pc || done) begin
                $display("RET %0d %0d %0d %0d %0d %0d", group_id, cycle,
                         sampled_pc, rom_addr, done, fault);
                if (measure)
                    $display("LANES %0d %0d %0d %h", group_id, cycle,
                             sampled_pc, sampled_lane_writes);
            end
        end
    end

    initial begin
        measure = $test$plusargs("MEASURE");
        input_file = $fopen("fixture.txt", "r");
        if (input_file == 0 ||
            $fscanf(input_file, "%d %d %d", valid_words, rom_length, group_count) != 3 ||
            valid_words < 1 || valid_words > SLOTS || rom_length < 1 || rom_length > 16 ||
            group_count < 1)
            $fatal(1, "Invalid memory test fixture");
        if (!$value$plusargs("TRACE_GROUP=%d", trace_group))
            trace_group = -1;
        $readmemh("rom.hex", rom, 0, rom_length - 1);
        for (int index = 0; index < SLOTS; index++) begin
            memory.a[index] = 'hdeadbeef;
            memory.b[index] = 'hfeedface;
            memory.c[index] = 32'd99;
        end
        for (int index = 0; index < valid_words; index++) begin
            if ($fscanf(input_file, "%h %h", a_word, b_word) != 2)
                $fatal(1, "Missing fixture input word");
            memory.a[index] = a_word;
            memory.b[index] = b_word;
        end

        @(negedge clk);
        reset = 0;
        for (group_id = 0; group_id < group_count; group_id++) begin
            @(negedge clk);
            if ($fscanf(input_file, "%d %h", group_base, dispatch_mask) != 2)
                $fatal(1, "Missing dispatch");
            a_base = 'h1000;
            b_base = 'h2000;
            c_base = 'h3000;
            if (group_id == trace_group) begin
                $dumpfile("tail.vcd");
                $dumpvars(0, clk, group_id, start_valid, start_ready, rom_addr, rom_data,
                          dut.group_q, dut.effective_mask, mem_req_valid, mem_req_ready,
                          mem_req_write, mem_req_addr, mem_req_wdata,
                          mem_rsp_valid, mem_rsp_ready, mem_rsp_rdata, done);
            end
            start_valid = 1;
            @(posedge clk);
            if (!start_ready)
                $fatal(1, "Start not accepted while idle");
            @(negedge clk);
            start_valid = 0;
            // Active accesses must use the latched dispatch fields.
            group_base = 32'h00001000;
            dispatch_mask = 4'h0;
            a_base = 0;
            b_base = 0;
            c_base = 0;
            begin : wait_group
                for (int edge_count = 0; edge_count < 80; edge_count++) begin
                    @(negedge clk);
                    if (done)
                        disable wait_group;
                end
                $fatal(1, "Dispatch %0d timed out", group_id);
            end
            if (fault || rom_addr != rom_length - 1)
                $fatal(1, "Dispatch %0d did not reach HALT", group_id);
        end
        $write("RESULT");
        for (int index = 0; index < SLOTS; index++)
            $write(" %08h", memory.c[index]);
        $display("");
        $fclose(input_file);
        $finish;
    end
endmodule
