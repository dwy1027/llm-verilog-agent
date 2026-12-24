module TopModule (
    input a,
    input b,
    input cin,
    output cout,
    output sum
);

    reg sum_reg;
    reg cout_reg;

    always @(*) begin
        sum_reg = a ^ b ^ cin;
        cout_reg = (a & b) | (cin & (a ^ b));
    end

    assign sum = sum_reg;
    assign cout = cout_reg;

endmodule
