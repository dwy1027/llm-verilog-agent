module TopModule (
  input  [3:0] in,
  output reg [1:0] idx,
  output valid
);
  assign valid = |in;
  always @(*) begin
    casez (in)
      4'b???1: idx = 2'd0;
      4'b??10: idx = 2'd1;
      4'b?100: idx = 2'd2;
      4'b1000: idx = 2'd3;
      default: idx = 2'd0;
    endcase
  end
endmodule
