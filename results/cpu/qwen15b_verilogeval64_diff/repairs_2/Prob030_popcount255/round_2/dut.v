module TopModule (
    input  [255:0] in,
    output [  7:0] out
);

    reg [255:0] count;

    always @(posedge in) begin
        count = count + in;
    end

    always @(posedge count) begin
        out = count[7:0];
    end

endmodule
