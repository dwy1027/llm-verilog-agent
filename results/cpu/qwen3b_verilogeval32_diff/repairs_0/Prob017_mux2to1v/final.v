module TopModule (
    input  a [99:0],
    input  b [99:0],
    input  sel,
    output out [99:0]
);

    assign out = sel ? b : a;

endmodule
