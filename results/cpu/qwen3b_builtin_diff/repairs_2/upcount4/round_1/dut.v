module TopModule (
    input        clk,
    input        rst,
    input        en,
    output [3:0] q
);

reg [3:0] q_reg;

always @(posedge clk or posedge rst) begin
    if (rst) begin
        q_reg <= 4'b0;
    end else if (en) begin
        q_reg <= q_reg + 1'b1;
        if (q_reg == 4'b15) begin
            q_reg <= 4'b0;
        end
    end
end

assign q = q_reg;

endmodule
