module TopModule (
    input  [3:0] a,
    input  [3:0] b,
    output [3:0] sum,
    output       cout
);

    reg [3:0] adderResult;
    reg [1:0] carry;

    always @(a, b) begin
        adderResult = a + b;
        carry = adderResult[3];
        sum = adderResult[2:0];
        cout = carry;
    end

endmodule
