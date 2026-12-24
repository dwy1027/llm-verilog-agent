module TopModule (
    input a,
    input b,
    output sum,
    output cout
);

    reg sum_reg;
    reg cout_reg;

    always @(*) begin
        sum_reg = a ^ b;
        cout_reg = a & b;
    end

    assign sum = sum_reg;
    assign cout = cout_reg;

endmodule
