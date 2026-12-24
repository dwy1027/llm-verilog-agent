`timescale 1ns/1ps
module tb;
  reg a, b;
  wire y;
  integer i, errors, samples;

  TopModule dut(.a(a), .b(b), .y(y));

  initial begin
    errors = 0;
    samples = 0;
    for (i = 0; i < 4; i = i + 1) begin
      {a, b} = i[1:0];
      #1;
      samples = samples + 1;
      if (y !== (a & b)) begin
        errors = errors + 1;
        $display("mismatch a=%b b=%b y=%b expected=%b", a, b, y, a & b);
      end
    end
    $display("Mismatches: %0d in %0d samples", errors, samples);
    if (errors == 0) $display("TEST PASSED");
    else $display("TEST FAILED");
    $finish;
  end
endmodule
