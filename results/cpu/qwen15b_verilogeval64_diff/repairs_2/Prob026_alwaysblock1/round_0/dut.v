module TopModule (
    input a,
    input b,
    output reg out_assign,
    output reg out_alwaysblock
);

    // Assign statement
    assign out_assign = a & b;

    // Combinational always block
    always @(a, b) begin
        out_alwaysblock = a & b;
    end

endmodule
