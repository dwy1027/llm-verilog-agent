module TopModule (
    input  in1,
    input  in2,
    output out
);

    reg and_out;

    always @(in1, in2) begin
        and_out = in1 & ~in2;
        out <= and_out;
    end

endmodule
