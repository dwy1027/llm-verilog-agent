module TopModule (
    input [99:0] in,
    output [99:0] out
);

always @(*) begin
    out <= in[99:0];
end

endmodule
