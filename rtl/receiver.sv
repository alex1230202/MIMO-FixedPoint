// 12 signed Q4.12 inputs (sign included in 4). Select the smallest common
// right shift with peak <= 127 * 2^shift. Round ties to even.
module shared_scale(input wire [191:0] raw, output reg [3:0] shift,
                    output wire [95:0] packed8);
    wire [15:0] mag[0:11];
    reg [15:0] peak;
    integer k;
    always @* begin
        peak=0;
        for(k=0;k<12;k=k+1) if(mag[k]>peak) peak=mag[k];
        shift=0;
        for(k=0;k<9;k=k+1) if(peak>(16'd127<<k)) shift=4'(k+1);
    end
    for(genvar i=0;i<12;i=i+1) begin: codes
        wire [15:0] word_i=raw[i*16+:16];
        wire neg=word_i[15];
        assign mag[i]=neg ? -word_i : word_i;
        // bit 8 is guard, lower bits contribute sticky (shift <= 9).
        wire [24:0] frac={mag[i],9'd0}>>shift;
        wire [7:0] rounded=frac[16:9]+{7'b0,frac[8] && (frac[9] || |frac[7:0])};
        assign packed8[i*8+:8]=neg ? -rounded : rounded;
    end
endmodule

module receiver(input wire clk,rst,in_valid,out_ready,
                input wire [191:0] raw,
                output wire in_ready,out_valid,
                output wire [3:0] decision,
                output wire [21:0] distance,
                output wire [3:0] shift_in);
    wire [95:0] codes;
    wire take;
    reg [95:0] buffer;
    reg valid;
    shared_scale quant(raw,shift_in,codes);
    assign in_ready=!rst && (!valid || take);
    always @(posedge clk) begin
        if(rst) valid<=0;
        else if(in_ready) begin
            valid<=in_valid;
            if(in_valid) buffer<=codes;
        end
    end
    ml_detector #(.W(8),.LANES(4),.OVERLAP(1)) core(
        clk,rst,valid,take,buffer,out_valid,out_ready,decision,distance);
endmodule
