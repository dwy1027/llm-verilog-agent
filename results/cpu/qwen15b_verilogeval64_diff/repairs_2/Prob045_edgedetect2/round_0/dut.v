module TopModule (
    input clk,
    input [7:0] in,
    output reg [7:0] anyedge
);

always @(posedge clk) begin
    for (int i = 0; i < 8; i++) begin
        if (in[i] != anyedge[i]) begin
            anyedge[i] = 1;
        end else begin
            anyedge[i] = 0;
        end
    end
end

endmodule
