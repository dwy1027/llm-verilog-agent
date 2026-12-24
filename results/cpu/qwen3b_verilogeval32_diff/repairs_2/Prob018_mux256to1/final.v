module TopModule (
    input  [255:0] in,
    input  [7:0] sel,
    output out
);

    reg [255:0] mux_out;

    always @(*) begin
        mux_out = in[sel];
    end

    assign out = mux_out;

endmodule
