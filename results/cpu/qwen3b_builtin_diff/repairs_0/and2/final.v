module TopModule (
    input a,
    input b,
    output y
);

    reg y_reg;

    always @(*) begin
        y_reg = a & b;
    end

    assign y = y_reg;

endmodule
