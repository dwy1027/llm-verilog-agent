module TopModule (
    input clk,
    input areset,
    input [7:0] d,
    output reg [7:0] q
);

    // D flip-flops with active high asynchronous reset
    reg [7:0] dff[7:0];

    always @(posedge clk or posedge areset) begin
        if (areset) begin
            // Reset all D flip-flops to 0
            dff <= 8'b00000000;
        end else begin
            // Trigger D flip-flops on positive edge of clk
            dff <= d;
        end
    end

    // Output is reset to 0
    assign q = dff;

endmodule
