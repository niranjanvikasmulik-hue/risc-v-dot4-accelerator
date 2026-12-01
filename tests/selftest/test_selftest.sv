`timescale 1ns/1ps

module test_selftest;
    logic clk = 0, reset = 1, start = 0;
    wire [3:0] done, pass, fail;
    always #5 clk = ~clk;

    selftest_check #(.CASE_ID(0)) serial (
        clk, reset, start, 1, done[0], pass[0], fail[0]);
    selftest_check #(.CASE_ID(1), .PARALLEL(1)) parallel (
        clk, reset, start, 1, done[1], pass[1], fail[1]);
    selftest_check #(.CASE_ID(2), .PARALLEL(1), .BAD_EXPECTATION(1)) mismatch (
        clk, reset, start, 1, done[2], pass[2], fail[2]);
    selftest_check #(.CASE_ID(3), .TIMEOUT_CYCLES(2), .EXPECT_TIMEOUT(1)) timeout_check (
        clk, reset, start, 1, done[3], pass[3], fail[3]);

    initial begin
        repeat (2) @(negedge clk);
        reset = 0;
        start = 1;
        @(negedge clk);
        start = 0;
        wait (&done);
        repeat (3) @(negedge clk);
        start = 1;
        @(negedge clk);
        start = 0;
        repeat (3) @(negedge clk);
        if (pass !== 4'b0011 || fail !== 4'b1100)
            $fatal(1, "Unexpected final verdicts");
        $display("PASS Day 17: serial, parallel, deliberate mismatch, and timeout.");
        $finish;
    end

    initial begin
        #1000;
        $fatal(1, "Day 17 simulation watchdog");
    end
endmodule
