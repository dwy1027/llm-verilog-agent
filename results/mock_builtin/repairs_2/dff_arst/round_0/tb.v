`timescale 1ns/1ps
module tb;
  reg clk, arst, d;
  wire q;
  integer errors, samples;

  TopModule dut(.clk(clk), .arst(arst), .d(d), .q(q));

  initial clk = 0;
  always #5 clk = ~clk;

  task check(input expected);
    begin
      samples = samples + 1;
      if (q !== expected) begin
        errors = errors + 1;
        $display("mismatch t=%0t q=%b expected=%b arst=%b d=%b", $time, q, expected, arst, d);
      end
    end
  endtask

  initial begin
    errors = 0;
    samples = 0;
    arst = 1;
    d = 1;
    #1;
    check(1'b0);
    #9;
    arst = 0;
    d = 1;
    @(posedge clk); #1;
    check(1'b1);
    d = 0;
    @(posedge clk); #1;
    check(1'b0);
    d = 1;
    @(negedge clk);
    arst = 1;
    #1;
    check(1'b0);
    arst = 0;
    d = 1;
    @(posedge clk); #1;
    check(1'b1);
    $display("Mismatches: %0d in %0d samples", errors, samples);
    if (errors == 0) $display("TEST PASSED");
    else $display("TEST FAILED");
    $finish;
  end
endmodule
