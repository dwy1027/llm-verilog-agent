`timescale 1ns/1ps
module tb;
  reg clk, rst, en;
  wire [3:0] q;
  integer errors, samples, i;
  reg [3:0] expected;

  TopModule dut(.clk(clk), .rst(rst), .en(en), .q(q));

  initial clk = 0;
  always #5 clk = ~clk;

  task check;
    begin
      samples = samples + 1;
      if (q !== expected) begin
        errors = errors + 1;
        $display("mismatch t=%0t q=%0d expected=%0d", $time, q, expected);
      end
    end
  endtask

  initial begin
    errors = 0;
    samples = 0;
    rst = 1;
    en = 0;
    expected = 4'd0;
    @(posedge clk); #1;
    check;
    rst = 0;
    en = 1;
    for (i = 0; i < 18; i = i + 1) begin
      @(posedge clk); #1;
      expected = expected + 4'd1;
      check;
    end
    en = 0;
    @(posedge clk); #1;
    check;
    rst = 1;
    @(posedge clk); #1;
    expected = 4'd0;
    check;
    $display("Mismatches: %0d in %0d samples", errors, samples);
    if (errors == 0) $display("TEST PASSED");
    else $display("TEST FAILED");
    $finish;
  end
endmodule
