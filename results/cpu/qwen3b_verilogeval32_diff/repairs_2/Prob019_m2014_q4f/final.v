module TopModule (
    input  in1,
    input  in2,
    output out
);

    reg and_out;

    and_out = in1 & in2;

    assign out = and_out;

endmodule
