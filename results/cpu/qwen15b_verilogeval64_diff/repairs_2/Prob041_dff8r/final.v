module TopModule (
    input clk,
    input reset,
    input [7:0] d,
    output reg [7:0] q
);

    reg [7:0] d_reg [0:7];
    reg [7:0] q_reg [0:7];

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            for (int i = 0; i < 8; i++) begin
                d_reg[i] <= 8'b0;
                q_reg[i] <= 8'b0;
            end
        end else begin
            for (int i = 0; i < 8; i++) begin
                d_reg[i] <= d[i];
                q_reg[i] <= d_reg[i];
            end
        end
    end

    assign q = q_reg[7];

endmodule
