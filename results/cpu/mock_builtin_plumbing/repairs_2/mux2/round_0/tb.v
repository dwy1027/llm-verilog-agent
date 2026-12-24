`timescale 1ns/1ps
module tb;
  reg sel, a, b;
  wire y;
  integer i, errors, samples;
  reg expected;

  TopModule dut(.sel(sel), .a(a), .b(b), .y(y));

  initial begin
    errors = 0;
    samples = 0;
    for (i = 0; i < 8; i = i + 1) begin
      {sel, a, b} = i[2:0];
      #1;
      expected = sel ? b : a;
      samples = samples + 1;
      if (y !== expected) begin
        errors = errors + 1;
        $display("mismatch sel=%b a=%b b=%b y=%b expected=%b", sel, a, b, y, expected);
      end
    end
    $display("Mismatches: %0d in %0d samples", errors, samples);
    if (errors == 0) $display("TEST PASSED");
    else $display("TEST FAILED");
    $finish;
  end
endmodule
