module tb_stream;
    bit clk,rst,in_valid,out_ready;
    wire in_ready,out_valid;
    wire [3:0] decision,shift_in;
    wire [21:0] distance;
    logic [191:0] raw;
    logic [95:0] codes;
    logic [3:0] shift;
    logic [25:0] expected,queue[0:7],stalled;
    integer fd,head,tail,cycle,last,stall_count;
    bit pending,was_stalled,eof,stress;
    receiver dut(.*);
    always #5 clk=~clk;
    initial begin
        stress=$test$plusargs("stress");
        fd=$fopen("build/stream.hex","r");
        if(fd==0) $fatal(1,"input");
        rst=1;
        @(negedge clk);
        rst=0;
        last=-1;
        while(!eof || tail!=head) begin
            if(!pending && !eof && (!stress || cycle%7!=0)) begin
                pending=($fscanf(fd,"%h %h %h %h",raw,codes,shift,expected)==4);
                eof=!pending;
            end
            in_valid=pending;
            out_ready=!stress || (cycle%19>6 && cycle%11!=1);
            #1;
            if(was_stalled && (!out_valid || {decision,distance}!==stalled))
                $fatal(1,"unstable output");
            was_stalled=out_valid && !out_ready;
            if(was_stalled) begin
                stalled={decision,distance};
                stall_count=stall_count+1;
            end
            if(out_valid && out_ready) begin
                if(head==tail || {decision,distance}!==queue[head%8])
                    $fatal(1,"decision or distance %d",head);
                if(!stress && (head==0 ? cycle!=6 : cycle-last!=4))
                    $fatal(1,"output interval %d",cycle);
                last=cycle;
                head=head+1;
            end
            if(in_valid && in_ready) begin
                if(shift_in!==shift || dut.codes!==codes) $fatal(1,"scale %d",tail);
                queue[tail%8]=expected;
                pending=0;
                tail=tail+1;
                if(tail-head>3) $fatal(1,"overflow");
            end
            cycle=cycle+1;
            if(cycle>2000000) $fatal(1,"timeout");
            @(negedge clk);
        end
        if(stress && stall_count==0) $fatal(1,"stress");
        if(out_valid) $fatal(1,"extra output");
        $display("PASS stream vectors=%0d cycles=%0d stalled=%0d",head,cycle,stall_count);
        $finish;
    end
endmodule
