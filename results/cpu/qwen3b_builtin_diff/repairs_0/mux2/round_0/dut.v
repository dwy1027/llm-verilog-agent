module TopModule (
    input  sel,
    input  a,
    input  b,
    output y
);

    reg y_reg;

    always @(posedge sel or posedge a or posedge b) begin
        if (sel == 1'b0) begin
            y_reg <= a;
        end else begin
            y_reg <= b;
        end
    end

    assign y = y_reg;

endmodule
