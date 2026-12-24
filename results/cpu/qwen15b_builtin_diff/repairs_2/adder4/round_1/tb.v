`timescale 1ns/1ps
module tb;
  reg  [3:0] a, b;
  wire [3:0] sum;
  wire       cout;
  integer i, errors, samples;
  reg  [4:0] expected;

  TopModule dut(.a(a), .b(b), .sum(sum), .cout(cout));

  initial begin
    errors = 0;
    samples = 0;
    for (i = 0; i < 256; i = i + 1) begin
      {a, b} = i[7:0];
      #1;
      expected = a + b;
      samples = samples + 1;
      if ({cout, sum} !== expected) begin
        errors = errors + 1;
        if (errors <= 8)
          $display("mismatch a=%0d b=%0d got=%b_%b expected=%b", a, b, cout, sum, expected);
      end
    end
    $display("Mismatches: %0d in %0d samples", errors, samples);
    if (errors == 0) $display("TEST PASSED");
    else $display("TEST FAILED");
    $finish;
  end
endmodule
