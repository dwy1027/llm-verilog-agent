module TopModule (
    input        clk,
    input        rst,
    input        sin,
    output [3:0] q
);

reg [3:0] q_reg;

always @(posedge clk or posedge rst) begin
    if (rst) begin
        q_reg <= 4'b0;
    end else begin
        q_reg <= {q_reg[2:0], sin};
    end
end

assign q = q_reg;

endmodule
