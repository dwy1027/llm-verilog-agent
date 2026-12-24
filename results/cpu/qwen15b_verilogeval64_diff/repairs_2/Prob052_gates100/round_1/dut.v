module TopModule (
    input  [99:0] in,
    output reg [99:0] out_and,
    output reg [99:0] out_or,
    output reg [99:0] out_xor
);

always @(in) begin
    out_and = in & in;
    out_or  = in | in;
    out_xor = in ^ in;
end

endmodule
