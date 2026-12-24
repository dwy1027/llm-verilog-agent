module TopModule (
    input ring,
    input vibrate_mode,
    output reg ringer,
    output reg motor
);

always @(posedge ring or posedge vibrate_mode) begin
    if (ring) begin
        ringer = 1;
        motor = 0;
    end else if (vibrate_mode) begin
        motor = 1;
    end else begin
        ringer = 0;
        motor = 0;
    end
end

endmodule
