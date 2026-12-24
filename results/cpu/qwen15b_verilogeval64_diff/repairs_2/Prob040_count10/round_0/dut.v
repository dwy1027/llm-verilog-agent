module TopModule (
    input clk,
    input reset,
    output reg [3:0] q
);

    reg [3:0] count = 4'b0000;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            count <= 4'b0000;
        end else begin
            count <= count + 1'b1;
            if (count == 4'b1001) begin
                count <= 4'b0000;
            end
        end
    end

    assign q = count;

endmodule
