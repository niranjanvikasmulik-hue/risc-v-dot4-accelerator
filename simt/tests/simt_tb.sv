`timescale 1ns/1ps

module simt_tb;
    localparam integer MAX_WORDS = 8;
    logic clk = 0;
    always #5 clk = ~clk;

    logic reset, start_valid, start_ready, busy, done, fault;
    logic [3:0] dispatch_mask;
    logic [15:0] rom_addr, rom_data;
    logic [15:0] rom [0:MAX_WORDS-1];
    logic [31:0] initial_regs [0:3][0:7];
    integer rom_length;
    integer file, case_count, case_id, selected_case, found;
    logic [3:0] input_mask;
    logic [15:0] scanned_word;
    logic [31:0] scanned_reg;

    logic mem_req_valid, mem_req_write, mem_rsp_ready;
    logic [31:0] mem_req_addr, mem_req_wdata;
    simt_core dut (
        .group_base(32'd0), .a_base(32'd0), .b_base(32'd0), .c_base(32'd0),
        .mem_req_ready(1'b0), .mem_rsp_valid(1'b0), .mem_rsp_rdata(32'd0), .*
    );
    assign rom_data = (rom_addr < rom_length) ? rom[rom_addr[2:0]] : 16'h0000;

    task automatic print_state;
        $write(" %04h %1h %1h %0d %0d %0d %0d", rom_addr,
               dut.dispatch_mask_q, dut.program_mask, busy, done, fault, start_ready);
        for (int lane = 0; lane < 4; lane++)
            for (int reg_index = 0; reg_index < 8; reg_index++)
                $write(" %08h", dut.registers[lane][reg_index]);
        $display("");
    endtask

    task automatic run_case;
        begin : execute_case
            @(negedge clk);
            reset = 1;
            start_valid = 1;  // An asserted start during reset must be ignored.
            dispatch_mask = input_mask;
            @(posedge clk);
            #1;
            $write("RESET %0d", case_id);
            print_state();

            @(negedge clk);
            reset = 0;
            @(posedge clk);
            #1;
            $write("START %0d", case_id);
            print_state();
            @(negedge clk);
            // This test-only preload happens after the accepted start clears the bank.
            for (int lane = 0; lane < 4; lane++)
                for (int reg_index = 0; reg_index < 8; reg_index++)
                    dut.registers[lane][reg_index] = initial_regs[lane][reg_index];

            for (int step_index = 0; step_index < MAX_WORDS; step_index++) begin
                // Deliberately keep a different start mask on the external bus.
                // While busy the RTL must use the mask held at the accepted start.
                dispatch_mask = ~input_mask;
                @(posedge clk);
                $write("STEP %0d %0d %04h %04h %1h %1h", case_id, step_index, rom_addr,
                       rom_data, dut.effective_mask, dut.lane_we);
                #1;
                print_state();
                @(negedge clk);
                if (done) begin
                    start_valid = 0;
                    disable execute_case;
                end
            end
            $fatal(1, "case %0d failed to finish within %0d instruction edges", case_id, MAX_WORDS);
        end
    endtask

    initial begin
        reset = 1;
        start_valid = 0;
        dispatch_mask = 0;
        rom_length = 0;
        found = 0;
        if (!$value$plusargs("CASE=%d", selected_case))
            selected_case = -1;
        if ($test$plusargs("VCD")) begin
            $dumpfile("masked-add.vcd");
            $dumpvars(0, clk, reset, start_valid, start_ready, rom_addr, rom_data,
                      busy, done, fault, dut.effective_mask, dut.lane_we);
        end
        file = $fopen("cases.txt", "r");
        if (file == 0 || $fscanf(file, "%d", case_count) != 1)
            $fatal(1, "cannot read stimulus file");
        for (int index = 0; index < case_count; index++) begin
            if ($fscanf(file, "%d %h %d", case_id, input_mask, rom_length) != 3 ||
                rom_length < 1 || rom_length > MAX_WORDS)
                $fatal(1, "bad stimulus header at entry %0d", index);
            for (int word_index = 0; word_index < rom_length; word_index++) begin
                if ($fscanf(file, "%h", scanned_word) != 1)
                    $fatal(1, "missing ROM word");
                rom[word_index] = scanned_word;
            end
            for (int lane = 0; lane < 4; lane++)
                for (int reg_index = 0; reg_index < 8; reg_index++) begin
                    if ($fscanf(file, "%h", scanned_reg) != 1)
                        $fatal(1, "missing initial register");
                    initial_regs[lane][reg_index] = scanned_reg;
                end
            if (selected_case == -1 || selected_case == case_id) begin
                run_case();
                found++;
            end
        end
        if (found == 0)
            $fatal(1, "no requested case found");
        $fclose(file);
        $finish;
    end
endmodule
