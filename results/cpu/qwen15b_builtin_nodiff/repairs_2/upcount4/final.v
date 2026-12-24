module TopModule (
    input clk,
    input rst,
    input en,
    output reg [3:0] q
);

always @(posedge clk or posedge rst) begin
    if (rst) begin
        q <= 4'b0000;
    end else if (en) begin
        q <= q + 1'b1;
        if (q == 4'b1111) begin
            q <= 4'b0000;
        end
    end
end

endmodule
