module TopModule (
    input  x,
    input  y,
    output z
);

    reg z_reg;

    always @(*) begin
        z_reg = (x ^ y) & x;
    end

    assign z = z_reg;

endmodule
