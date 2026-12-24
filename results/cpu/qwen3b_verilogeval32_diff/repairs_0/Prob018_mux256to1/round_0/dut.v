module TopModule (
    input  in [255:0],
    input  sel [7:0],
    output out
);

    reg [255:0] mux_out;

    always @(*) begin
        mux_out = in[sel];
    end

    assign out = mux_out[0];

endmodule
