module TopModule (
    input  [3:0] a,
    input  [3:0] b,
    output [3:0] sum,
    output       cout
);

    reg [3:0] sum_reg;
    reg cout_reg;

    always @(*) begin
        sum_reg = a + b;
        cout_reg = sum_reg[3];
        sum = sum_reg[2:0];
    end

endmodule
