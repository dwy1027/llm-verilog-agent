module TopModule (
    input  a,
    input  b,
    input  sel,
    output out
);

    reg out;

    assign out = sel ? b : a;

endmodule
