module TopModule (
    input  clk,
    input  arst,
    input  d,
    output q
);

reg q;

always @(posedge clk or posedge arst) begin
    if (arst) begin
        q <= 1'b0;
    end else begin
        q <= d;
    end
end

endmodule
