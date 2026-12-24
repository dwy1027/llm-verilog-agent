module TopModule (
    input  [7:0] a,
    input  [7:0] b,
    output [7:0] s,
    output reg  overflow
);

    // Add the two 8-bit numbers
    reg [7:0] sum = a + b;

    // Check for overflow
    assign overflow = (a[7] == 1'b1 && b[7] == 1'b1 && sum[7] == 1'b0) ||
                      (a[7] == 1'b0 && b[7] == 1'b0 && sum[7] == 1'b1);

    // Assign the result to s
    assign s = sum;

endmodule
