module TopModule (
    input clk,
    input in,
    output out
);

    reg [1:0] q;
    reg [1:0] d;

    always @(posedge clk) begin
        d <= in ^ q;
        q <= d;
    end

    assign out = q;

endmodule
