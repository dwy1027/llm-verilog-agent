module TopModule (
    input [7:0] in,
    output parity
);

    reg [7:0] data;
    reg parity_bit;

    always @(posedge clk) begin
        data = in;
        parity_bit = data[0] ^ data[1] ^ data[2] ^ data[3] ^ data[4] ^ data[5] ^ data[6] ^ data[7];
        parity = parity_bit;
    end

endmodule
