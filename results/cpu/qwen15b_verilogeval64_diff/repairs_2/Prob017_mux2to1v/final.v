module TopModule (
    input [9:0] a,
    input [9:0] b,
    input sel,
    output reg [9:0] out
);

always @(*) begin
    if (sel == 0) out = a;
    else out = b;
end

endmodule
