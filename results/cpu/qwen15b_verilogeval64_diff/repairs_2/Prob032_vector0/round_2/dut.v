module TopModule (
    input vec3 inVec,
    output reg outv[2:0],
    output reg o0,
    output reg o1,
    output reg o2
);

    assign outv[2] = inVec[2];
    assign outv[1] = inVec[1];
    assign outv[0] = inVec[0];
    assign o0 = inVec[0];
    assign o1 = inVec[1];
    assign o2 = inVec[2];

endmodule
