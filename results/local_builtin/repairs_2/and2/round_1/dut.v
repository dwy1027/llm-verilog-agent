module TopModule (
    input  a,
    input  b,
    output y
);

always @(a or b) begin
    if (a && b) begin
        y <= 1'b1;
    end else begin
        y <= 1'b0;
    end
end

endmodule
