module TopModule (
    input  [3:0] in,
    output [1:0] idx,
    output       valid
);

    reg [1:0] idx_reg;
    reg valid_reg;

    always @(*) begin
        valid_reg = |in;
        idx_reg = in[3] ? 2'b11 : in[2] ? 2'b10 : in[1] ? 2'b01 : in[0] ? 2'b00 : 2'b00;
    end

    assign idx = idx_reg;
    assign valid = valid_reg;

endmodule
