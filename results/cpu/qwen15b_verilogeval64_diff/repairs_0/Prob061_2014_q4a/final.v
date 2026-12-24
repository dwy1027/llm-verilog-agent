module TopModule (
    input clk,
    input w,
    input R,
    input E,
    input L,
    output Q
);

    reg [7:0] shiftRegister = 8'b00000000; // Initialize shift register to 0

    always @(posedge clk) begin
        if (E) begin
            if (R) begin
                shiftRegister[7:0] = w; // Load value into shift register
            end else if (L) begin
                shiftRegister[7:0] <= shiftRegister[6:0]; // Shift left
            end else begin
                shiftRegister <= shiftRegister << 1; // Shift right
            end
        end
        Q <= shiftRegister[0]; // Output the least significant bit of the shift register

    end

endmodule
