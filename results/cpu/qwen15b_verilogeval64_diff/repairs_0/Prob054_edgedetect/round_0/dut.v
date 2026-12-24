module TopModule (
    input clk,
    input [7:0] in,
    output reg [7:0] pedge
);

always @(posedge clk) begin
    if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 1;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 1) begin
        pedge[0] = 0;
    end else if (in[0] == 0 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 1 && in[1] == 0) begin
        pedge[0] = 0;
    end else if (in[0] == 0
