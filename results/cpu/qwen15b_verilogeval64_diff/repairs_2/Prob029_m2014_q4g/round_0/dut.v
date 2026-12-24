module TopModule (
    input  in1,
    input  in2,
    input  in3,
    output out
);

    reg out;

    always @(in1, in2, in3) begin
        out = ~in1 ^ in2 ^ in3;
    end

endmodule
