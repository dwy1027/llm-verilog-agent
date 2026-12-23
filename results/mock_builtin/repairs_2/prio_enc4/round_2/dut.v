module TopModule (
  input  [3:0] in,
  output reg [1:0] idx,
  output valid
);
  assign valid = |in;
  always @(*) begin
    casez (in)
      4'b1???: idx = 2'd3;
      4'b01??: idx = 2'd2;
      4'b001?: idx = 2'd1;
      4'b0001: idx = 2'd0;
      default: idx = 2'd0;
    endcase
  end
endmodule
