module tb #(parameter integer W=8, parameter integer LANES=1);
    localparam integer M=2*W+6;
    localparam integer N=16/LANES;
    bit clk, rst, in_valid, out_ready;
    wire in_ready, out_valid;
    logic [12*W-1:0] samples;
    wire [3:0] decision;
    wire [M-1:0] distance;
    logic [3:0] expected;
    logic [M-1:0] expected_cost;
    integer fd, count, i;
    string filename;
    ml_detector #(.W(W),.LANES(LANES)) dut(.*);
    always #5 clk=~clk;

    task automatic tick;
        @(posedge clk);
        @(negedge clk);
    endtask

    initial begin
        if (!$value$plusargs("file=%s",filename)) $fatal(1,"missing file");
        fd=$fopen(filename,"r");
        if (fd==0) $fatal(1,"cannot open vectors");
        count=0;
        rst=1;
        tick();
        rst=0;
        in_valid=1;
        samples='1;
        tick();
        repeat(2) tick();
        rst=1;
        tick();
        rst=0;
        in_valid=0;
        #1;
        if (out_valid || !in_ready) $fatal(1,"reset failed");
        while ($fscanf(fd,"%h %h %h",samples,expected,expected_cost)==3) begin
            in_valid=1;
            out_ready=1;
            #1;
            if (!in_ready) $fatal(1,"input blocked at %0d",count);
            tick();
            in_valid=0;
            samples=~samples;
            out_ready=0;
            for (i=0;i<N;i=i+1) begin
                if (out_valid || in_ready) $fatal(1,"early result");
                tick();
            end
            if (!out_valid || decision!==expected || distance!==expected_cost)
                $fatal(1,"vector=%0d actual=%h/%h expected=%h/%h",count,decision,distance,expected,expected_cost);
            repeat(count%4) begin
                tick();
                if (!out_valid || in_ready || decision!==expected || distance!==expected_cost)
                    $fatal(1,"stall corrupted output");
            end
            count=count+1;
        end
        $fclose(fd);
        if (count!=12289) $fatal(1,"incomplete input");
        out_ready=1;
        tick();
        if (out_valid) $fatal(1,"duplicate result");
        $display("PASS W=%0d LANES=%0d vectors=%0d latency=%0d",W,LANES,count,N);
        $finish;
    end
endmodule
