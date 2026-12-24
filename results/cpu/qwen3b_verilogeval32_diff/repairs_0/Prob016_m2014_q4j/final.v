module TopModule (
    input  x [3:0],
    input  y [3:0],
    output sum [4:0]
);

    reg [4:0] sum_reg;

    always @(*) begin
        sum_reg = x + y;
    end

    assign sum = sum_reg;

endmodule
