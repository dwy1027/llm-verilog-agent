`timescale 1ns/1ps
module tb;
  reg  [3:0] in;
  wire [1:0] idx;
  wire       valid;
  integer i, errors, samples;
  reg [1:0] exp_idx;
  reg exp_valid;

  TopModule dut(.in(in), .idx(idx), .valid(valid));

  initial begin
    errors = 0;
    samples = 0;
    for (i = 0; i < 16; i = i + 1) begin
      in = i[3:0];
      #1;
      exp_valid = |in;
      if (in[3]) exp_idx = 2'd3;
      else if (in[2]) exp_idx = 2'd2;
      else if (in[1]) exp_idx = 2'd1;
      else exp_idx = 2'd0;
      samples = samples + 1;
      if (valid !== exp_valid || idx !== exp_idx) begin
        errors = errors + 1;
        $display("mismatch in=%b idx=%0d valid=%b expected idx=%0d valid=%b",
                 in, idx, valid, exp_idx, exp_valid);
      end
    end
    $display("Mismatches: %0d in %0d samples", errors, samples);
    if (errors == 0) $display("TEST PASSED");
    else $display("TEST FAILED");
    $finish;
  end
endmodule
