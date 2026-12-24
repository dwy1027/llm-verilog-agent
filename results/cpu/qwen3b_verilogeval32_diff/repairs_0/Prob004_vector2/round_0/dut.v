module TopModule (
    input  in  [31:0],
    output out [31:0]
);

    reg [31:0] reversed;

    always @(*) begin
        reversed = in[31:0] << 24 | in[23:16] << 16 | in[15:8] << 8 | in[7:0];
    end

    assign out = reversed;

endmodule
