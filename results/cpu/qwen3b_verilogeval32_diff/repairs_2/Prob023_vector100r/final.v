module TopModule (
    input  in  [99:0],
    output out [99:0]
);

    reg [99:0] out_reg;

    always @(*) begin
        out_reg = in;
    end

    assign out = out_reg;

endmodule
