// Each bit of idx selects +1 (0) or -1 (1) for I0,Q0,I1,Q1, LSB first.
// Inputs: y0,y1,G00,G01,G10,G11 as signed real/imag pairs, low word first.
module distance_lane #(parameter integer W=8) (
    input wire [12*W-1:0] vec,
    input wire [3:0] idx,
    output wire [2*W+5:0] metric
);
    localparam integer R=W+3;
    wire signed [R-1:0] v[0:11];
    wire [2*R-1:0] sq[0:3];
    for (genvar n=0;n<12;n=n+1) begin: unpack_words
        assign v[n]={{3{vec[n*W+W-1]}},vec[n*W+:W]};
    end
    function automatic signed [R-1:0] flip(input signed [R-1:0] a, input neg);
        flip=neg ? -a : a;
    endfunction
    for (genvar k=0;k<2;k=k+1) begin: residual
        localparam integer B=4+4*k;
        wire signed [R-1:0] re,im;
        assign re=v[2*k] - flip(v[B],idx[0]) + flip(v[B+1],idx[1])
                         - flip(v[B+2],idx[2]) + flip(v[B+3],idx[3]);
        assign im=v[2*k+1] - flip(v[B+1],idx[0]) - flip(v[B],idx[1])
                           - flip(v[B+3],idx[2]) - flip(v[B+2],idx[3]);
        assign sq[2*k]=re*re;
        assign sq[2*k+1]=im*im;
    end
    assign metric=(sq[0]+sq[1])+(sq[2]+sq[3]);
endmodule

module ml_detector #(parameter integer W=8, parameter integer LANES=1, parameter bit OVERLAP=0) (
    input wire clk, rst,
    input wire in_valid,
    output wire in_ready,
    input wire [12*W-1:0] samples,
    output reg out_valid,
    input wire out_ready,
    output reg [3:0] decision,
    output reg [2*W+5:0] distance
);
    // Supported LANES: 1,2,4,8. Synchronous active-high reset.
    localparam integer M=2*W+6;
    localparam [3:0] LAST=4'(16-LANES);
    reg busy;
    reg [12*W-1:0] held;
    reg [3:0] base;
    reg [M-1:0] best;
    reg [3:0] label;
    wire [M-1:0] cost[0:LANES-1];
    wire [3:0] id[0:LANES-1];
    for(genvar j=0;j<LANES;j=j+1) begin: lanes
        assign id[j]=base+4'(j);
        distance_lane #(.W(W)) u_lane(held,id[j],cost[j]);
    end

    reg [M-1:0] min_cost;
    reg [3:0] min_id;
    integer n;
    always @* begin
        min_cost=best;
        min_id=label;
        for(n=0;n<LANES;n=n+1)
            if(cost[n]<min_cost) begin
                min_cost=cost[n];
                min_id=id[n];
            end
    end
    assign in_ready=!rst && (!busy || (OVERLAP && base==LAST)) && (!out_valid || out_ready);
    always @(posedge clk) begin
        if(rst) begin
            busy<=0;
            out_valid<=0;
        end else begin
            if(out_ready) out_valid<=0;
            if(busy && (!OVERLAP || !out_valid || out_ready)) begin
                best<=min_cost;
                label<=min_id;
                base<=base+4'(LANES);
                if(base==LAST) begin
                    decision<=min_id;
                    distance<=min_cost;
                    out_valid<=1;
                    busy<=0;
                end
            end
            // On the last candidate group, publish the old result and
            // latch the next input on the same edge. Backpressure gates retirement.
            if(in_valid && in_ready) begin
                held<=samples;
                base<=0;
                best<={M{1'b1}};
                label<=0;
                busy<=1;
            end
        end
    end
endmodule
