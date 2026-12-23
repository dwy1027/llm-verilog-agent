module TopModule (
    input  [3:0] in,
    output [1:0] idx,
    output       valid
);

    always @(in) begin
        valid = 1'b0;
        idx = 2'b00;

        for (int i = 0; i < 4; i++) begin
            if (in[i] == 1'b1) begin
                valid = 1'b1;
                idx = i;
                break;
            end
        end
    end

endmodule
