module TopModule (
    input  in     [15:0],
    output out_hi [7:0],
    output out_lo [7:0]
);

    // Assign the lower 8 bits to out_lo
    assign out_lo = in[7:0];

    // Assign the upper 8 bits to out_hi
    assign out_hi = in[15:8];

endmodule
