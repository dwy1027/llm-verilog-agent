module TopModule (
    input  vec [2:0] inv,
    output outv [2:0],
    output o2,
    output o1,
    output o0
);

    // Assign the input vector to the output vector
    assign outv = inv;

    // Assign the individual bits of the input vector to the output bits
    assign o0 = inv[0];
    assign o1 = inv[1];
    assign o2 = inv[2];

endmodule
