`timescale 1ns/1ps

module smoke_register (
    input  logic       clk,
    input  logic       reset,
    input  logic       enable,
    input  logic [7:0] data_in,
    output logic [7:0] data_out
);
    always_ff @(posedge clk) begin
        if (reset)
            data_out <= 8'h00;
        else if (enable)
            data_out <= data_in;
    end
endmodule
