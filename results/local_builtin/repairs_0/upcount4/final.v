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

    always @(posedge clk) begin
        if (rst) begin
            q <= 0;
        end else if (en) begin
            q <= reg_q;
        end
    end

endmodule
