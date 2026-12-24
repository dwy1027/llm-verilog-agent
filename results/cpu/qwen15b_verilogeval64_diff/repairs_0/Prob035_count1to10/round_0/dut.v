module TopModule (
    input clk,
    input reset,
    output reg [3:0] q
);

    reg [3:0] count = 4'b0001; // Initial count

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            count <= 4'b0001; // Reset to 1
        end else begin
            count <= count + 1'b1; // Increment count
        end
    end

    assign q = count; // Output the current count

endmodule
