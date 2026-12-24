module TopModule (
    input  wire [2:0] in,
    output reg [2:0] outv,
    output reg o2,
    output reg o1,
    output reg o0
);

    // Assign the input vector to the output vector
    assign outv = in;

    // Assign the individual bits of the input vector to the output bits
    assign o0 = in[0];
    assign o1 = in[1];
    assign o2 = in[2];

endmodule
