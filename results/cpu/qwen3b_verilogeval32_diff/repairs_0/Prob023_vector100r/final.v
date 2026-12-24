module TopModule (
    input  in  [99:0],
    output out [99:0]
);

    reg [99:0] reversed;

    always @(*) begin
        reversed = in;
    end

    assign out = reversed;

endmodule
