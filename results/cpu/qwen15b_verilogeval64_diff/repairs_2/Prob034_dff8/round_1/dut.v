module TopModule (
    input clk,
    input [7:0] d,
    output [7:0] q
);

    reg [7:0] d_reg [0:7];
    reg [7:0] q_reg [0:7];

    always @(posedge clk) begin
        for (int i = 0; i < 8; i++) begin
            d_reg[i] <= d[i];
            q_reg[i] <= d_reg[i];
        end
    end

    assign q = q_reg[7];

endmodule
