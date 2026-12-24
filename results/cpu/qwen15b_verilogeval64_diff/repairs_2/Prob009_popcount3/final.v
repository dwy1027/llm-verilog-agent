module TopModule (
    input  [2:0] in,
    output [1:0] out
);

    reg [2:0] count;

    always @(in) begin
        count = 0;
        for (int i = 0; i < 3; i++) begin
            count = count + in[i];
        end
        out = count[1];
    end

endmodule
