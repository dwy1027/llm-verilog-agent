module TopModule (
    input  in  [2:0],
    output out [1:0]
);

    reg [1:0] count;

    always @(*) begin
        count = 0;
        for (int i = 0; i < 3; i++) begin
            if (in[i] == 1) begin
                count = count + 1;
            end
        end
    end

    assign out = count;

endmodule
