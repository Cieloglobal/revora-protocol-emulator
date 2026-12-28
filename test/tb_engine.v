`timescale 1ns/1ps
module tb;
reg clk=0,reset=1,start=0,load=0;
reg [7:0] addr=0; reg [15:0] instruction=0; reg [3:0] pins_in=0;
wire [3:0] pins_out,pins_oe,sampled; wire busy,error; wire [7:0] received;
engine dut(.*);
always #5 clk=~clk;
task tick; begin @(posedge clk); #1; end endtask
task put(input [7:0] a,input [15:0] w); begin addr=a; instruction=w; load=1; tick; load=0; end endtask
task launch; begin start=1; tick; start=0; end endtask
initial begin
 tick; reset=0; launch; if(!error || busy) $fatal(1,"empty start");
 put(0,16'h200f); put(1,16'ha000); launch; tick; tick;
 if(!error || busy || pins_oe!=0) $fatal(1,"error halt");
 put(1,16'h0000); launch; tick; tick;
 if(error || busy || pins_oe!=0) $fatal(1,"normal halt");
 put(0,16'h50ff); launch; tick; tick;
 if(!error || busy) $fatal(1,"invalid address");
 put(0,16'hf000); launch; tick;
 if(!error || busy) $fatal(1,"invalid opcode");
 put(0,16'h5000); launch; repeat(65536) tick;
 if(!error || busy) $fatal(1,"watchdog");
 $display("PASS six directed RTL scenarios"); $finish;
end
endmodule
