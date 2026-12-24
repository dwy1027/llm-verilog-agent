module TopModule (
    input  in  [1023:0],
    input  sel [7:0],
    output out [3:0]
);

    reg [3:0] out_reg;

    always @(*) begin
        out_reg = in[sel * 4 + 3:sel * 4];
    end

    assign out = out_reg;

endmodule
