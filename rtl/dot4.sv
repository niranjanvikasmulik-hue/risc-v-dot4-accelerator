`timescale 1ns/1ps

module dot4 #(
    parameter bit PARALLEL = 1'b0
) (
    input  logic        clk,
    input  logic        reset,
    input  logic        req_valid,
    output logic        req_ready,
    input  logic [31:0] req_a,
    input  logic [31:0] req_b,
    input  logic [3:0]  req_mask,
    output logic        rsp_valid,
    input  logic        rsp_ready,
    output logic [31:0] rsp_result
);
    typedef enum logic [1:0] {IDLE, ACCUMULATE, RESPONSE, REDUCE} state_t;
    state_t state;

    logic [31:0] a_q, b_q;
    logic [3:0] mask_q;
    logic capture, stage_done, publish;
    logic signed [17:0] result_sum;

    assign req_ready = (state == IDLE);
    assign rsp_valid = (state == RESPONSE);
    assign capture = req_valid && req_ready;
    assign publish = (state == REDUCE)
                     || (!PARALLEL && state == ACCUMULATE && stage_done);

    if (PARALLEL) begin : parallel_datapath
        logic signed [15:0] products [0:3];
        logic signed [16:0] pair01, pair23;

        for (genvar lane = 0; lane < 4; lane++) begin : products_by_lane
            logic signed [7:0] lane_a, lane_b;
            assign lane_a = $signed(a_q[8*lane +: 8]);
            assign lane_b = $signed(b_q[8*lane +: 8]);
            always_ff @(posedge clk) begin
                if (reset)
                    products[lane] <= '0;
                else if (state == ACCUMULATE)
                    products[lane] <= mask_q[lane] ? lane_a * lane_b : 16'sd0;
            end
        end

        // Extend each operand before adding. Two 16384 products need 17 bits.
        assign pair01 = $signed({products[0][15], products[0]})
                      + $signed({products[1][15], products[1]});
        assign pair23 = $signed({products[2][15], products[2]})
                      + $signed({products[3][15], products[3]});
        assign result_sum = $signed({pair01[16], pair01})
                          + $signed({pair23[16], pair23});
        assign stage_done = 1'b1;
    end else begin : serial_datapath
        logic [1:0] lane_q;
        logic [4:0] lane_base;
        logic signed [7:0] lane_a, lane_b;
        logic signed [15:0] product, lane_term;
        logic signed [17:0] sum_q;

        assign lane_base = {lane_q, 3'b000};
        assign lane_a = $signed(a_q[lane_base +: 8]);
        assign lane_b = $signed(b_q[lane_base +: 8]);
        assign product = lane_a * lane_b;
        assign lane_term = mask_q[lane_q] ? product : 16'sd0;
        assign result_sum = sum_q + $signed({{2{lane_term[15]}}, lane_term});
        assign stage_done = (lane_q == 2'd3);

        always_ff @(posedge clk) begin
            if (reset || capture) begin
                lane_q <= '0;
                sum_q <= '0;
            end else if (state == ACCUMULATE) begin
                sum_q <= result_sum;
                if (!stage_done)
                    lane_q <= lane_q + 2'd1;
            end
        end
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            state      <= IDLE;
            a_q        <= '0;
            b_q        <= '0;
            mask_q     <= '0;
            rsp_result <= '0;
        end else begin
            if (publish)
                rsp_result <= {{14{result_sum[17]}}, result_sum};

            case (state)
                IDLE: begin
                    if (capture) begin
                        a_q    <= req_a;
                        b_q    <= req_b;
                        mask_q <= req_mask;
                        state  <= ACCUMULATE;
                    end
                end

                ACCUMULATE: begin
                    if (stage_done)
                        state <= PARALLEL ? REDUCE : RESPONSE;
                end

                REDUCE: state <= RESPONSE;

                RESPONSE: begin
                    if (rsp_ready)
                        state <= IDLE;
                end

                default: state <= IDLE;
            endcase
        end
    end
endmodule
