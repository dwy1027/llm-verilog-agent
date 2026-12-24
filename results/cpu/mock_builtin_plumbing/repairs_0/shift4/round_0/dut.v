module TopModule (
  input        clk,
  input        rst,
  input        sin,
  output reg [3:0] q
);
  always @(posedge clk) begin
    if (rst) q <= 4'd0;
    else     q <= {sin, q[3:1]};
  end
endmodule
