module TopModule (
    input a,
    input b,
    output y
);

always @(a or b) begin
    if (a && b) y <= 1'b1;
    else y <= 1'b0;
end

endmodule
