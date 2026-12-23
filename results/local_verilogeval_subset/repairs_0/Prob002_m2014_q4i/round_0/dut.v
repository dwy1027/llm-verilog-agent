module TopModule (
    output reg out
);

always @(posedge clk or negedge rst) begin
    out <= 0;
end

endmodule
