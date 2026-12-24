module TopModule (
    input  sel,
    input  a,
    input  b,
    output y
);

always @(sel, a, b) begin
    if (sel == 0) begin
        y <= a;
    end else begin
        y <= b;
    end
end

endmodule
