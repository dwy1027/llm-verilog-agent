module TopModule (
    input a,
    input b,
    output out
);

    reg out;

    always @(*) begin
        out = ~ (a ^ b);
    end

endmodule
