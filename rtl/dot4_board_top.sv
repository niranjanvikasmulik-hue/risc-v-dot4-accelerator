`timescale 1ns/1ps

module dot4_board_top #(
    parameter bit PARALLEL = 1'b0
) (
    input  logic clk, reset,
    output logic pass, fail
);
    // Hold the self-test in reset while the external reset is released.
    logic [1:0] reset_pipe;
    logic reset_sync, started, start;
    logic busy, done;

    always_ff @(posedge clk or posedge reset) begin
        if (reset)
            reset_pipe <= 2'b11;
        else
            reset_pipe <= {reset_pipe[0], 1'b0};
    end
    assign reset_sync = reset_pipe[1];
    assign start = !reset_sync && !started;

    always_ff @(posedge clk) begin
        if (reset_sync)
            started <= 1'b0;
        else
            started <= 1'b1;
    end

    dot4_selftest #(.PARALLEL(PARALLEL)) selftest (
        .clk(clk), .reset(reset_sync), .start(start), .busy(busy), .done(done),
        .pass(pass), .fail(fail)
    );
endmodule
