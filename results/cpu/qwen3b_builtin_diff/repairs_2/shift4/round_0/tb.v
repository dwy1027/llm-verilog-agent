`timescale 1ns/1ps
module tb;
  reg clk, rst, sin;
  wire [3:0] q;
  integer errors, samples, i;
  reg [3:0] expected;
  reg [7:0] pattern;

  TopModule dut(.clk(clk), .rst(rst), .sin(sin), .q(q));

  initial clk = 0;
  always #5 clk = ~clk;

  initial begin
    errors = 0;
    samples = 0;
    pattern = 8'b10110010;
    rst = 1;
    sin = 0;
    expected = 4'd0;
    @(posedge clk); #1;
    samples = samples + 1;
    if (q !== expected) errors = errors + 1;
    rst = 0;
    for (i = 0; i < 8; i = i + 1) begin
      sin = pattern[7-i];
      @(posedge clk); #1;
      expected = {expected[2:0], sin};
      samples = samples + 1;
      if (q !== expected) begin
        errors = errors + 1;
        $display("mismatch i=%0d q=%b expected=%b", i, q, expected);
      end
    end
    $display("Mismatches: %0d in %0d samples", errors, samples);
    if (errors == 0) $display("TEST PASSED");
    else $display("TEST FAILED");
    $finish;
  end
endmodule
