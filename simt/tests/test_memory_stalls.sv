`timescale 1ns/1ps

module test_memory_stalls;
    logic clk = 0, reset = 1, start_valid = 0, start_ready, busy, done, fault;
    logic req_block = 0, rsp_block = 0;
    logic [3:0] dispatch_mask = 0;
    logic [31:0] group_base = 0, a_base = 'h1000, b_base = 'h2000, c_base = 'h3000;
    logic [15:0] rom_addr, rom_data;
    logic mem_req_valid, mem_req_ready, mem_req_write, mem_rsp_valid, mem_rsp_ready;
    logic [31:0] mem_req_addr, mem_req_wdata, mem_rsp_rdata;
    integer valid_words = 4;
    integer reads = 0, responses = 0, stores = 0, advances = 0, load_writes = 0;
    integer scenario = 1;
    logic [15:0] old_pc;
    logic [31:0] old_register;

    always #5 clk = ~clk;

    simt_core dut (.*);
    memory_stub memory (.*);
    assign rom_data = rom_addr == 0 ? 16'h3200 :
                      rom_addr == 1 ? 16'h5200 :
                      rom_addr == 2 ? 16'hf000 : 16'h0000;

    always @(posedge clk) begin
        if (reset) begin
            reads = 0;
            responses = 0;
            stores = 0;
            advances = 0;
            load_writes = 0;
        end else if (busy) begin
            old_pc = rom_addr;
            old_register = dut.registers[0][1];
            if (mem_req_valid && mem_req_ready) begin
                if (mem_req_write)
                    stores++;
                else
                    reads++;
                $display("REQ case=%0d t=%0d pc=%0d write=%b addr=%08h data=%08h",
                         scenario, $time, rom_addr, mem_req_write, mem_req_addr, mem_req_wdata);
            end
            if (mem_rsp_valid && mem_rsp_ready) begin
                responses++;
                $display("RSP case=%0d t=%0d pc=%0d data=%08h",
                         scenario, $time, rom_addr, mem_rsp_rdata);
            end
            #1;
            if (rom_addr != old_pc) begin
                if (rom_addr !== old_pc + 16'd1)
                    $fatal(1, "PC jumped from %0d to %0d", old_pc, rom_addr);
                advances++;
                $display("ADV case=%0d sampled=%0d pc=%0d next_pc=%0d",
                         scenario, $time, old_pc, rom_addr);
            end
            if (dut.registers[0][1] !== old_register) begin
                load_writes++;
                $display("LOAD_WRITE case=%0d sampled=%0d r1=%08h",
                         scenario, $time, dut.registers[0][1]);
            end
        end
    end

    task automatic initialize_fixture(input logic [31:0] first, second);
        memory.a[0] = first;
        memory.a[1] = second;
        memory.a[2] = 33;
        memory.a[3] = 44;
        for (int word = 0; word < 8; word++)
            memory.c[word] = 99;
    endtask

    task automatic launch(input logic [31:0] base, input logic [3:0] mask);
        @(negedge clk);
        start_valid = 1;
        group_base = base;
        dispatch_mask = mask;
        @(posedge clk);
        if (!start_ready)
            $fatal(1, "Start did not handshake");
        @(negedge clk);
        start_valid = 0;
    endtask

    task automatic stall_request(input logic write_flag,
                                 input logic [31:0] address, payload,
                                 input logic [15:0] pc);
        wait (mem_req_valid);
        repeat (3) begin
            @(posedge clk);
            if ({mem_req_valid, mem_req_ready, mem_req_write, mem_req_addr, mem_req_wdata}
                !== {1'b1, 1'b0, write_flag, address, payload} || rom_addr !== pc)
                $fatal(1, "Request changed while ready was low");
            $display("STALL t=%0d pc=%0d write=%b addr=%08h data=%08h",
                     $time, pc, write_flag, address, payload);
        end
        @(negedge clk);
        req_block = 0;
        @(posedge clk);
        if ({mem_req_valid, mem_req_ready, mem_req_write, mem_req_addr, mem_req_wdata}
            !== {1'b1, 1'b1, write_flag, address, payload})
            $fatal(1, "Released request did not match");
        @(negedge clk);
    endtask

    task automatic wait_for_halt;
        wait (done);
        @(negedge clk);
        if (fault !== 0 || busy !== 0 || rom_addr !== 16'd2)
            $fatal(1, "Wrong HALT state");
    endtask

    task automatic verify_totals(input integer count);
        if (reads != count || responses != count || stores != count ||
            load_writes != count || advances != 2)
            $fatal(1, "Wrong transfer or advance counts for case %0d", scenario);
        $display("COUNTS case=%0d reads=%0d responses=%0d stores=%0d load_writes=%0d advances=%0d",
                 scenario, reads, responses, stores, load_writes, advances);
    endtask

    task automatic apply_reset;
        reset = 1;
        @(posedge clk);
        #2;
        if ({busy, done, fault, memory.waiting, mem_req_valid, mem_rsp_ready, mem_rsp_valid}
            !== 7'b0 || rom_addr !== 16'd0 || dut.registers[0][1] !== 32'd0 ||
            dut.pending !== 4'd0)
            $fatal(1, "Reset did not clear pending state");
        @(negedge clk);
        reset = 0;
    endtask

    initial begin
        initialize_fixture(11, 77);
        @(negedge clk);
        reset = 0;
        req_block = 1;
        rsp_block = 1;
        launch(0, 4'h1);
        stall_request(0, 32'h1000, 0, 0);
        req_block = 1;
        repeat (3) begin
            @(posedge clk);
            if (!memory.waiting || mem_rsp_valid !== 0 || mem_rsp_ready !== 1 ||
                rom_addr !== 16'd0 || dut.registers[0][1] !== 32'd0 ||
                reads != 1 || responses != 0 || advances != 0)
                $fatal(1, "Core advanced before the delayed response");
            $display("RESPONSE_WAIT t=%0d pc=0 r1=0", $time);
        end
        @(negedge clk);
        rsp_block = 0;
        @(posedge clk);
        if (!mem_rsp_valid || !mem_rsp_ready || mem_rsp_rdata !== 32'd11)
            $fatal(1, "Delayed response did not transfer");
        #2;
        if (rom_addr !== 16'd1 || dut.registers[0][1] !== 32'd11)
            $fatal(1, "Delayed response did not retire its load");
        stall_request(1, 32'h3000, 32'd11, 1);
        wait_for_halt();
        verify_totals(1);
        if (memory.c[0] !== 32'd11 || memory.c[1] !== 32'd99)
            $fatal(1, "Stalled copy wrote wrong output");

        scenario = 2;
        rsp_block = 1;
        launch(1, 4'h1);
        wait (memory.waiting);
        @(negedge clk);
        if (mem_rsp_rdata !== 32'd77 || rom_addr !== 16'd0 ||
            reads != 2 || responses != 1 || stores != 1 || load_writes != 1)
            $fatal(1, "Abort did not start from one unanswered read");
        $display("ABORT t=%0d pending_word=%0d committed_c0=%0d",
                 $time, mem_rsp_rdata, memory.c[0]);
        apply_reset();
        if (memory.c[0] !== 32'd11 || memory.c[1] !== 32'd99)
            $fatal(1, "Reset corrupted committed memory");
        $display("RESET_CLEARED t=%0d c0=%0d c1=%0d outstanding=%b",
                 $time, memory.c[0], memory.c[1], memory.waiting);

        scenario = 3;
        rsp_block = 0;
        initialize_fixture(42, 102);
        launch(0, 4'h1);
        wait_for_halt();
        verify_totals(1);
        if (memory.c[0] !== 32'd42 || memory.c[1] !== 32'd99)
            $fatal(1, "Restart accepted stale data or wrote the wrong output");

        scenario = 4;
        apply_reset();
        initialize_fixture(42, 102);
        launch(0, 4'h0);
        wait_for_halt();
        verify_totals(0);
        for (int word = 0; word < 8; word++)
            if (memory.c[word] !== 32'd99)
                $fatal(1, "Zero mask changed output word %0d", word);
        $display("PASS Day 19: request stalls, delayed response, reset recovery, and zero mask.");
        $finish;
    end

    initial begin
        #1600;
        $fatal(1, "Day 19 simulation watchdog");
    end
endmodule
