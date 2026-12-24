module TopModule (
    input  [3:0] x,
    input  [3:0] y,
    output reg [4:0] sum
);

    // 4-bit adder with full adders
    always @(*) begin
        reg [3:0] carry = 0;
        reg [4:0] sum = 0;

        for (int i = 0; i < 4; i++) begin
            sum[i] = x[i] ^ y[i] ^ carry;
            carry = (x[i] & y[i]) | (carry & (x[i] ^ y[i]));
        end

        // Overflow bit
        sum[4] = carry;
    end

endmodule
