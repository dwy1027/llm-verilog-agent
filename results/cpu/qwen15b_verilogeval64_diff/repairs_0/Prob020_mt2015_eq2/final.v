module TopModule (
    input  A [1:0],
    input  B [1:0],
    output z
);

    assign z = A[1] == B[1] && A[0] == B[0];

endmodule
