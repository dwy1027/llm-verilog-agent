module TopModule (
    input clk,
    input w,
    input R,
    input E,
    input L,
    output Q
);

    reg [7:0] shiftRegister;
    reg [7:0] nextShiftRegister;

    always @(posedge clk) begin
        if (E) begin
            if (R) begin
                nextShiftRegister = w;
            end else begin
                nextShiftRegister = shiftRegister;
            end
        end else begin
            nextShiftRegister = shiftRegister;
        end

        if (L) begin
            nextShiftRegister = nextShiftRegister << 1;
            nextShiftRegister[0] = 0;
        end

        Q <= nextShiftRegister[7];
    end

endmodule
