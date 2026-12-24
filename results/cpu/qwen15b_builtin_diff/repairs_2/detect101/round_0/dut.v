module TopModule (
    input clk,
    input rst,
    input din,
    output detected
);

    reg [2:0] state = 3'b000;
    reg [2:0] prev_state = 3'b000;
    reg detected_reg = 1'b0;

    always @(posedge clk or posedge rst) begin
        if (rst) begin
            state <= 3'b000;
            prev_state <= 3'b000;
            detected_reg <= 1'b0;
        end else begin
            prev_state <= state;
            case (state)
                3'b000: begin
                    if (din == 1'b1) begin
                        state <= 3'b001;
                    end
                end
                3'b001: begin
                    if (din == 1'b0) begin
                        state <= 3'b010;
                    end
                end
                3'b010: begin
                    if (din == 1'b1) begin
                        state <= 3'b000;
                        detected_reg <= 1'b1;
                    end
                end
                default: begin
                    state <= 3'b000;
                    detected_reg <= 1'b0;
                end
            endcase
        end
    end

    assign detected = detected_reg;

endmodule
