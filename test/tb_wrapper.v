`timescale 1ns/1ps
module tb_wrapper;
reg clk=0, rst_n=0, ena=1;
reg [7:0] ui_in=0,uio_in=0;
wire [7:0] uo_out,uio_out,uio_oe;
tt_um_revora_protocol_engine dut(.*);
always #5 clk=~clk;
task tick; begin @(posedge clk); #1; end endtask
initial begin
 tick; rst_n=1;
 uio_in=8'h40; ui_in=0; tick;
 uio_in=8'h80; ui_in=0; tick;
 uio_in=8'hc0; ui_in=0; tick;
 uio_in=8'h20; ui_in=1; tick;
 if(!uio_out[4]) $fatal(1,"start failed");
 tick; if(uio_out[4]) $fatal(1,"halt failed");
 repeat(5) begin tick; if(uio_out[4]) $fatal(1,"held start retriggered"); end
 uio_in=0; tick; uio_in=8'h20; tick;
 if(!uio_out[4]) $fatal(1,"second start failed");
 ena=0; tick; if(uio_oe!=0) $fatal(1,"disabled outputs");
 $display("PASS wrapper host handshake"); $finish;
end
endmodule
