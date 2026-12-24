module TopModule (
    input in,
    output out
);

    reg out;

    always @(*) begin
        out = ~in;
    end

endmodule
