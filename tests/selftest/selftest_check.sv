`timescale 1ns/1ps

module selftest_check #(
    parameter bit PARALLEL = 1'b0,
    parameter int CASE_ID = 0,
    parameter bit BAD_EXPECTATION = 1'b0,
    parameter int TIMEOUT_CYCLES = 16,
    parameter bit EXPECT_TIMEOUT = 1'b0
) (
    input logic clk, reset, start,
    input integer episode,
    output logic done, pass, fail
);
    localparam bit EXPECT_FAIL = BAD_EXPECTATION || EXPECT_TIMEOUT;
    logic busy;
    integer requests, responses;
    bit terminal_seen;
    dot4_selftest #(
        .PARALLEL(PARALLEL), .TIMEOUT_CYCLES(TIMEOUT_CYCLES),
        .EXPECTED_TAIL(BAD_EXPECTATION ? 32'd7621 : 32'd7620)
    ) dut (.clk(clk), .reset(reset), .start(start), .busy(busy),
           .done(done), .pass(pass), .fail(fail));

    always @(posedge clk) begin
        if (reset) begin
            requests = 0;
            responses = 0;
            terminal_seen = 0;
            #1;
            if ({busy, done, pass, fail} !== 4'b0000)
                $fatal(1, "case %0d: reset failed to clear status", CASE_ID);
        end else begin
            if (start && !busy && !done)
                $display("START case=%0d run=%0d time_ns=%0d", CASE_ID, episode, $time);
            if (dut.req_valid && dut.req_ready) begin
                if (terminal_seen || requests != responses || requests > 1)
                    $fatal(1, "case %0d: request out of order", CASE_ID);
                if ((requests == 0 &&
                    {dut.req_a, dut.req_b, dut.req_mask} !== {32'h80808080, 32'h80808080, 4'hf}) ||
                    (requests == 1 &&
                    {dut.req_a, dut.req_b, dut.req_mask} !== {32'h63636381, 32'h636363c4, 4'h1}))
                    $fatal(1, "case %0d: incorrect request vector", CASE_ID);
                $display("REQ case=%0d run=%0d vector=%0d time_ns=%0d a=%08h b=%08h mask=%h",
                         CASE_ID, episode, requests, $time, dut.req_a, dut.req_b, dut.req_mask);
                requests++;
            end
            if (dut.rsp_valid && dut.rsp_ready) begin
                if (terminal_seen || requests != responses + 1 || responses > 1)
                    $fatal(1, "case %0d: response out of order", CASE_ID);
                if (dut.rsp_result !== (responses == 0 ? 32'd65536 : 32'd7620))
                    $fatal(1, "case %0d: wrong DOT4 data", CASE_ID);
                $display("RSP case=%0d run=%0d vector=%0d time_ns=%0d result=%0d",
                         CASE_ID, episode, responses, $time, dut.rsp_result);
                responses++;
            end
            #1;
            if (terminal_seen && (done !== 1'b1 || busy !== 1'b0 ||
                                  pass !== !EXPECT_FAIL || fail !== EXPECT_FAIL))
                $fatal(1, "case %0d: terminal result failed to hold", CASE_ID);
            if (done && !terminal_seen) begin
                if (busy !== 1'b0 || pass !== !EXPECT_FAIL || fail !== EXPECT_FAIL ||
                    requests != (EXPECT_TIMEOUT ? 1 : 2) || responses != (EXPECT_TIMEOUT ? 0 : 2))
                    $fatal(1, "case %0d: wrong terminal result", CASE_ID);
                $display("DONE case=%0d run=%0d sampled_ns=%0d pass=%0b fail=%0b requests=%0d responses=%0d",
                         CASE_ID, episode, $time, pass, fail, requests, responses);
                terminal_seen = 1;
            end
        end
    end
endmodule
