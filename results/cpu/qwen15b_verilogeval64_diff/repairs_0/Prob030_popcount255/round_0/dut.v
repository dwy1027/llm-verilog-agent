module TopModule (
    input  [255:0] in,
    output [  7:0] out
);

    // Population count logic
    reg [7:0] count;

    always @(in) begin
        count = 0;
        for (int i = 0; i < 256; i++) begin
            count[i] = in[i];
        end
        out = count;
    end

endmodule
