module TopModule (
    input  [2:0] a,
    input  [2:0] b,
    output [2:0] out_or_bitwise,
    output [2:0] out_or_logical,
    output [5:0] out_not
);

    // Compute bitwise-OR of a and b
    assign out_or_bitwise = a | b;

    // Compute logical-OR of a and b
    assign out_or_logical = a || b;

    // Compute inverse of b in the upper half of out_not
    assign out_not[5:3] = ~b;

    // Compute inverse of a in the lower half of out_not
    assign out_not[2:0] = ~a;

endmodule
