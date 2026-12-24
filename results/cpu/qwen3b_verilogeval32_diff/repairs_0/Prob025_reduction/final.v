module TopModule (
    input  [7:0] in,
    output parity
);

    reg [7:0] data_bits;
    reg parity_bit;

    assign data_bits = in;
    assign parity_bit = data_bits[0] ^ data_bits[1] ^ data_bits[2] ^ data_bits[3] ^ data_bits[4] ^ data_bits[5] ^ data_bits[6] ^ data_bits[7];

    assign parity = parity_bit;

endmodule
