module TopModule (
    input clk,
    input rst,
    input en,
    output reg [3:0] q
);

    reg [3:0] reg_q = 0;

    always @(posedge clk or posedge rst) begin
        if (rst) begin
            reg_q <= 0;
        end else if (en) begin
            reg_q <= (reg_q + 1) % 16;
        end
    end

    initial begin
        #1 rst = 1'b1;
        #1 rst = 1'b0;
    end

endmodule
