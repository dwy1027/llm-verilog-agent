module TopModule (
    input clk,
    input rst,
    input din,
    output detected
);

    reg [2:0] state = 3'b000;
    reg [2:0] next_state = 3'b000;
    reg detected_reg = 1'b0;

    always @(posedge clk or posedge rst) begin
        if (rst) begin
            state <= 3'b000;
            detected_reg <= 1'b0;
        end else begin
            case (state)
                3'b000: begin
                    if (din == 1'b1) begin
                        next_state <= 3'b001;
                    end else begin
                        next_state <= 3'b000;
                    end
                end
                3'b001: begin
                    if (din == 1'b1) begin
                        next_state <= 3'b010;
                    end else begin
                        next_state <= 3'b001;
                    end
                end
                3'b010: begin
                    if (din == 1'b1) begin
                        next_state <= 3'b011;
                    end else begin
                        next_state <= 3'b010;
                    end
                end
                3'b011: begin
                    if (din == 1'b1) begin
                        next_state <= 3'b100;
                    end else begin
                        next_state <= 3'b011;
                    end
                end
                3'b100: begin
                    detected_reg <= 1'b1;
                    next_state <= 3'b000;
                end
                default: begin
                    next_state <= 3'b000;
                end
            endcase

            state <= next_state;
        end
    end

    assign detected = detected_reg;

endmodule
