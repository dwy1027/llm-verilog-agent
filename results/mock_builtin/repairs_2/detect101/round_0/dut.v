module TopModule (
  input  clk,
  input  rst,
  input  din,
  output detected
);
  localparam S0 = 2'd0, S1 = 2'd1, S2 = 2'd2, S3 = 2'd3;
  reg [1:0] state;

  always @(posedge clk) begin
    if (rst) state <= S0;
    else begin
      case (state)
        S0: state <= din ? S1 : S0;
        S1: state <= din ? S1 : S2;
        S2: state <= din ? S3 : S0;
        S3: state <= din ? S1 : S2;
        default: state <= S0;
      endcase
    end
  end

  assign detected = (state == S2);
endmodule
