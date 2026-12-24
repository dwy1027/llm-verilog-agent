module TopModule (
    input  in  [7:0],
    output out [7:0]
);

    reg [7:0] reversed;

    always @(*) begin
        reversed = in;
    end

    assign out = reversed;

endmodule
