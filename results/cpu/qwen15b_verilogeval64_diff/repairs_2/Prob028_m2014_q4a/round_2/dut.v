module TopModule (
    input  d,
    input  ena,
    output q
);

always @(posedge ena or posedge d) begin
    if (ena) q <= d;
end

endmodule
