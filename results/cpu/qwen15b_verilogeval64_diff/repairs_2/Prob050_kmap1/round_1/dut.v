module TopModule (
    input a,
    input b,
    input c,
    output out
);

    always @(a, b, c) begin
        out <= a & b & c;
    end

endmodule
