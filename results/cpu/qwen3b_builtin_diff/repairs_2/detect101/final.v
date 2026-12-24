module TopModule (
    input  clk,
    input  rst,
    input  din,
    output detected
);

    reg detected_reg;

    always @(posedge clk or posedge rst) begin
        if (rst) begin
            detected_reg <= 0;
        end else begin
            if (din == 1 && detected_reg == 1) begin
                detected_reg <= 0;
            end else if (din == 1 && detected_reg == 0) begin
                detected_reg <= 1;
            end
        end
    end

    assign detected = detected_reg;

endmodule
