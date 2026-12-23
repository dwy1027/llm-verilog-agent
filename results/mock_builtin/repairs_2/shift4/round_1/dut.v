module TopModule (
  input        clk,
  input        rst,
  input        sin,
  output reg [3:0] q
);
  always @(posedge clk) begin
    if (rst) q <= 4'd0;
    else     q <= {q[2:0], sin};
  end
endmodule
