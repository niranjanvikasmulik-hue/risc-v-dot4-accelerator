`timescale 1ns/1ps

module test_selftest_repeat;
    logic clk = 0, reset = 1, start = 0;
    wire [1:0] done, pass, fail;
    wire board_pass, board_fail;
    integer episode = 0, board_starts = 0;

    always #5 clk = ~clk;

    selftest_check #(.CASE_ID(0)) serial (
        clk, reset, start, episode, done[0], pass[0], fail[0]);
    selftest_check #(.CASE_ID(1), .PARALLEL(1)) parallel (
        clk, reset, start, episode, done[1], pass[1], fail[1]);
    dot4_board_top board (.clk(clk), .reset(reset), .pass(board_pass), .fail(board_fail));

    always @(posedge clk) begin
        if (board.reset_sync)
            board_starts = 0;
        else if (board.start) begin
            board_starts++;
            $display("AUTO_START run=%0d time_ns=%0d", episode, $time);
        end
    end

    initial begin
        $dumpfile("selftest-repeat.vcd");
        $dumpvars(0, clk, reset, start, done, pass, fail, board_pass, board_fail,
                  board.reset_sync, board.start,
                  serial.dut.req_valid, serial.dut.req_ready, serial.dut.rsp_valid,
                  serial.dut.rsp_ready, serial.dut.rsp_result, serial.dut.tail,
                  parallel.dut.req_valid, parallel.dut.req_ready, parallel.dut.rsp_valid,
                  parallel.dut.rsp_ready, parallel.dut.rsp_result, parallel.dut.tail);
        for (episode = 1; episode <= 2; episode++) begin
            @(negedge clk);
            reset = 1;
            start = 0;
            repeat (2) @(posedge clk);
            #1;
            if ({done, pass, fail, board_pass, board_fail} !== 8'b0)
                $fatal(1, "Run %0d retained status across reset", episode);
            $display("RESET run=%0d sampled_ns=%0d statuses=0", episode, $time);
            @(negedge clk);
            reset = 0;
            start = 1;
            @(negedge clk);
            start = 0;
            wait ((&done) && board_pass);
            repeat (6) @(negedge clk);
            if (pass !== 2'b11 || fail !== 2'b00 || board_pass !== 1'b1 ||
                board_fail !== 1'b0 || board_starts != 1)
                $fatal(1, "Run %0d had an invalid sticky result or extra automatic start", episode);
            $display("HOLD run=%0d time_ns=%0d serial=pass parallel=pass board_top=pass auto_starts=%0d",
                     episode, $time, board_starts);
        end
        $display("PASS Day 18: two fresh runs in both modes and one automatic start per board reset.");
        $finish;
    end

    initial begin
        #1500;
        $fatal(1, "Day 18 simulation watchdog");
    end
endmodule
