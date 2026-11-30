`timescale 1ns/1ps

module test_timing;
    logic clk = 0;
    logic reset = 1;
    logic req_valid = 0;
    logic rsp_ready = 0;
    logic [31:0] req_a = 0, req_b = 0;
    logic [3:0] req_mask = 0;
    wire serial_ready, parallel_ready, serial_valid, parallel_valid;
    wire [31:0] serial_result, parallel_result;

    always #5 clk = ~clk;

    dot4_timing #(.PARALLEL(1'b0)) serial (
        .clk(clk), .reset(reset), .req_valid(req_valid), .req_ready(serial_ready),
        .req_a(req_a), .req_b(req_b), .req_mask(req_mask),
        .rsp_valid(serial_valid), .rsp_ready(rsp_ready), .rsp_result(serial_result)
    );
    dot4_timing #(.PARALLEL(1'b1)) parallel (
        .clk(clk), .reset(reset), .req_valid(req_valid), .req_ready(parallel_ready),
        .req_a(req_a), .req_b(req_b), .req_mask(req_mask),
        .rsp_valid(parallel_valid), .rsp_ready(rsp_ready), .rsp_result(parallel_result)
    );

    task automatic check_sample(
        input logic [31:0] a, b,
        input logic [3:0] mask,
        input logic [31:0] expected
    );
        @(negedge clk);
        if ({serial_ready, parallel_ready} !== 2'b11)
            $fatal(1, "Timing-top ready samples did not settle");
        req_a = a;
        req_b = b;
        req_mask = mask;
        req_valid = 1;

        @(posedge clk);  // The input registers sample the pulse here.
        #1;
        if ({serial_valid, parallel_valid} !== 2'b00)
            $fatal(1, "Response visible on the input sampling edge");
        @(negedge clk);
        req_valid = 0;

        for (int age = 1; age <= 8; age++) begin
            @(posedge clk);
            #1;
            if (serial_valid !== (age >= 6) || parallel_valid !== (age >= 4))
                $fatal(1, "Wrong registered valid at edge %0d", age);
            if ((serial_valid && serial_result !== expected) ||
                (parallel_valid && parallel_result !== expected))
                $fatal(1, "Wrong registered response at edge %0d", age);
        end

        @(negedge clk);
        rsp_ready = 1;
        repeat (3) @(posedge clk);
        #1;
        if ({serial_valid, parallel_valid} !== 2'b00 ||
            {serial_ready, parallel_ready} !== 2'b11)
            $fatal(1, "Registered response did not clear after ready was sampled");
        @(negedge clk);
        rsp_ready = 0;
        $display("mask=0x%0h result=%0d serial_first_valid=6 parallel_first_valid=4",
                 mask, $signed(expected));
    endtask

    initial begin
        repeat (4) @(negedge clk);
        reset = 0;
        repeat (3) @(negedge clk);
        check_sample(32'h80808080, 32'h80808080, 4'hf, 32'd65536);
        check_sample(32'h63636381, 32'h636363c4, 4'h1, 32'd7620);
        $display("PASS registered timing-top smoke test");
        $finish;
    end
endmodule
