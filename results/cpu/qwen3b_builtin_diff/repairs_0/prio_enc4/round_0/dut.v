module TopModule (
    input [3:0] in,
    output [1:0] idx,
    output       valid
);

    reg [1:0] idx_reg;
    reg valid_reg;

    always @(*) begin
        idx_reg = 2'b0;
        valid_reg = 0;

        for (int i = 3; i >= 0; i--) begin
            if (in[i]) begin
                idx_reg = i;
                valid_reg = 1;
                break;
            end
        end
    end

    assign idx = idx_reg;
    assign valid = valid_reg;

endmodule
