module TopModule (
    input clk,
    input reset,
    output reg [3:0] q
);

    reg [3:0] count = 4'b0000;
    reg [1:0] state = 2'b00;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            count = 4'b0000;
            state = 2'b00;
        end else begin
            case (state)
                2'b00: begin
                    count = count + 1;
                    if (count == 4'b1001) begin
                        count = 4'b0000;
                        state = 2'b01;
                    end
                end
                2'b01: begin
                    count = count + 1;
                    if (count == 4'b1010) begin
                        count = 4'b0000;
                        state = 2'b10;
                    end
                end
                2'b10: begin
                    count = count + 1;
                    if (count == 4'b1011) begin
                        count = 4'b0000;
                        state = 2'b11;
                    end
                end
                2'b11: begin
                    count = count + 1;
                    if (count == 4'b1100) begin
                        count = 4'b0000;
                        state = 2'b00;
                    end
                end
            endcase
        end
    end

    assign q = count;

endmodule
