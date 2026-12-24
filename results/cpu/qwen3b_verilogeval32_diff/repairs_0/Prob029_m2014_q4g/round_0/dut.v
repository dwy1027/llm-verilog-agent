module TopModule (
    input  in1,
    input  in2,
    input  in3,
    output out
);

    reg xnor_out;
    reg xor_out;

    // XNOR gate
    assign xnor_out = in1 ^ in2;

    // XOR gate
    assign xor_out = xnor_out ^ in3;

    // Assign XOR output to the output port
    assign out = xor_out;

endmodule
