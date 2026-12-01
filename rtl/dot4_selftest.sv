`timescale 1ns/1ps

module dot4_selftest #(
    parameter bit PARALLEL = 1'b0,
    parameter int unsigned TIMEOUT_CYCLES = 16,
    parameter logic [31:0] EXPECTED_TAIL = 32'd7620
) (
    input  logic clk, reset, start,
    output logic busy, done, pass, fail
);
    typedef enum logic [1:0] {IDLE, ISSUE, WAIT_RESULT, TERMINAL} state_t;
    state_t state;
    localparam int AGE_BITS = (TIMEOUT_CYCLES > 1) ? $clog2(TIMEOUT_CYCLES) : 1;
    localparam logic [AGE_BITS-1:0] LAST_AGE = AGE_BITS'(TIMEOUT_CYCLES - 1);

    logic tail;
    logic [AGE_BITS-1:0] age;
    logic req_valid, req_ready, rsp_valid, rsp_ready;
    logic [31:0] req_a, req_b, rsp_result, expected;
    logic [3:0] req_mask;

    assign busy = state == ISSUE || state == WAIT_RESULT;
    assign done = pass || fail;
    assign req_valid = !reset && state == ISSUE;
    assign rsp_ready = !reset && state == WAIT_RESULT;
    assign req_a = tail ? 32'h63636381 : 32'h80808080;
    assign req_b = tail ? 32'h636363c4 : 32'h80808080;
    assign req_mask = tail ? 4'h1 : 4'hf;
    assign expected = tail ? EXPECTED_TAIL : 32'd65536;

    dot4 #(.PARALLEL(PARALLEL)) core (
        .clk(clk), .reset(reset), .req_valid(req_valid), .req_ready(req_ready),
        .req_a(req_a), .req_b(req_b), .req_mask(req_mask), .rsp_valid(rsp_valid),
        .rsp_ready(rsp_ready), .rsp_result(rsp_result)
    );

    // TIMEOUT_CYCLES is a positive per-vector budget, covering ISSUE and WAIT_RESULT.
    // A response accepted on the final allowed edge is still compared.
    always_ff @(posedge clk) begin
        if (reset) begin
            state <= IDLE;
            tail <= 1'b0;
            age <= '0;
            pass <= 1'b0;
            fail <= 1'b0;
        end else begin
            case (state)
                IDLE: if (start) begin
                    state <= ISSUE;
                end
                ISSUE, WAIT_RESULT: begin
                    if (rsp_valid && rsp_ready) begin
                        if (rsp_result == expected) begin
                            if (tail) begin
                                pass <= 1'b1;
                                state <= TERMINAL;
                            end else begin
                                tail <= 1'b1;
                                age <= '0;
                                state <= ISSUE;
                            end
                        end else begin
                            fail <= 1'b1;
                            state <= TERMINAL;
                        end
                    end else if (age == LAST_AGE) begin
                        fail <= 1'b1;
                        state <= TERMINAL;
                    end else begin
                        age <= age + 1'b1;
                        if (req_valid && req_ready)
                            state <= WAIT_RESULT;
                    end
                end
                TERMINAL: begin end
                default: begin
                    fail <= 1'b1;
                    state <= TERMINAL;
                end
            endcase
        end
    end
endmodule
