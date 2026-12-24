module TopModule (
    input clk,
    input j,
    input k,
    output reg Q
);

    reg Qold;

    always @(posedge clk) begin
        Qold <= Q;
        Q <= j ^ k ^ Qold;
    end

endmodule
