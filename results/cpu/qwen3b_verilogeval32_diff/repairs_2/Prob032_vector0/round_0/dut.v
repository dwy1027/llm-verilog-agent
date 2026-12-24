module TopModule (
    input  vec [2:0] in,
    output outv [2:0],
    output o2,
    output o1,
    output o0
);

    // Assign the input vector to the output vector
    assign outv = in;

    // Assign the individual bits of the input vector to the output bits
    assign o0 = in[0];
    assign o1 = in[1];
    assign o2 = in[2];

endmodule
