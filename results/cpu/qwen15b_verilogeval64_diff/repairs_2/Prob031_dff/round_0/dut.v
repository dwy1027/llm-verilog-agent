module TopModule (
    input clk,
    input d,
    input q
);

    reg d_reg;
    reg q_reg;

    always @(posedge clk) begin
        d_reg <= d;
        q_reg <= d_reg;
    end

    assign q = q_reg;

endmodule
