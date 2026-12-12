// 8-bit, four-lane DUT driven at the earliest legal initiation interval.
module replay;
    bit clk, rst, in_valid, out_ready;
    wire in_ready, out_valid;
    logic [95:0] samples;
    wire [3:0] decision;
    wire [21:0] distance;
    integer fd, sink, n;
    ml_detector #(.W(8),.LANES(4)) dut(.*);
    always #5 clk=~clk;
    initial begin
        if ($test$plusargs("wave")) begin
            $dumpfile("results/example.vcd");
            $dumpvars(0,replay);
        end
        fd=$fopen("build/replay.hex","r");
        sink=$fopen("build/out.hex","w");
        if (fd==0 || sink==0) $fatal(1,"open");
        rst=1;
        out_ready=1;
        @(negedge clk);
        rst=0;
        n=0;
        while ($fscanf(fd,"%h",samples)==1) begin
            in_valid=1;
            #1;
            if (!in_ready) $fatal(1,"not ready");
            @(negedge clk);
            in_valid=0;
            repeat(4) @(negedge clk);
            if (!out_valid) $fatal(1,"missing transaction");
            $fwrite(sink,"%01x %06x\n",decision,distance);
            n=n+1;
        end
        @(negedge clk);
        $fclose(fd);
        $fclose(sink);
        $display("replayed %0d vectors",n);
        $finish;
    end
endmodule
