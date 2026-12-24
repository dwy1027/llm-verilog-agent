module TopModule (
    input clk,
    input reset,
    output reg [9:0] q
);

    reg [9:0] count = 0;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            count <= 0;
        end else begin
            count <= count + 1;
        end
    end

    assign q = count;

endmodule
