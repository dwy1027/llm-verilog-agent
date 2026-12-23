`timescale 1ns/1ps
module tb;
  reg clk, rst, din;
  wire detected;
  integer errors, samples, i;
  reg [15:0] stream;
  reg [2:0] window;
  reg expected;

  TopModule dut(.clk(clk), .rst(rst), .din(din), .detected(detected));

  initial clk = 0;
  always #5 clk = ~clk;

  initial begin
    errors = 0;
    samples = 0;
    stream = 16'b1101011010110101;
    rst = 1;
    din = 0;
    window = 3'b000;
    @(posedge clk); #1;
    samples = samples + 1;
    if (detected !== 1'b0) begin
      errors = errors + 1;
      $display("mismatch during reset detected=%b", detected);
    end
    rst = 0;
    window = 3'b000;
    for (i = 0; i < 16; i = i + 1) begin
      din = stream[15-i];
      @(posedge clk); #1;
      window = {window[1:0], din};
      expected = (window == 3'b101);
      samples = samples + 1;
      if (detected !== expected) begin
        errors = errors + 1;
        $display("mismatch i=%0d din=%b detected=%b expected=%b window=%b",
                 i, din, detected, expected, window);
      end
    end
    $display("Mismatches: %0d in %0d samples", errors, samples);
    if (errors == 0) $display("TEST PASSED");
    else $display("TEST FAILED");
    $finish;
  end
endmodule
