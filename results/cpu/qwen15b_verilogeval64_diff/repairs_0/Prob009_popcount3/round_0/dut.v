module TopModule (
    input  [2:0] in,
    output [1:0] out
);

    reg [2:0] count;

    always @(posedge in) begin
        count = count + in;
    end

    always @(posedge count) begin
        out = count[1];
    end

endmodule
