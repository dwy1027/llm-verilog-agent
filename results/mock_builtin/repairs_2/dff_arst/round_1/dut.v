module TopModule (
  input  clk,
  input  arst,
  input  d,
  output reg q
);
  always @(posedge clk or posedge arst) begin
    if (arst) q <= 1'b0;
    else      q <= d;
  end
endmodule
