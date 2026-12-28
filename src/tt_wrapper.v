// SPDX-License-Identifier: Apache-2.0
// Experimental pin mapping; not a validated Tiny Tapeout submission.
module tt_um_revora_protocol_engine(input wire [7:0] ui_in, output wire [7:0] uo_out,
 input wire [7:0] uio_in, output wire [7:0] uio_out, output wire [7:0] uio_oe,
 input wire ena, clk, rst_n);
 reg [7:0] address, low_byte;
 wire [3:0] out_p, oe_p, sampled;
 wire busy, error; wire [7:0] received;
 // uio_in[7:6] command: 00 idle, 01 address, 10 low byte, 11 write high byte.
 // uio_in[5] start. Host holds each command for one rising edge.
 wire [1:0] cmd=uio_in[7:6];
 reg start_prev;
 wire start_req = uio_in[5] && cmd==0;
 always @(posedge clk) begin
 if(!rst_n || !ena) start_prev<=0;
 else start_prev<=start_req;
 end
 always @(posedge clk) begin
 if(!rst_n || !ena) begin address<=0; low_byte<=0; end
 else if(!busy) begin
 if(cmd==1) address<=ui_in;
 if(cmd==2) low_byte<=ui_in;
 end
 end
 engine core(.clk(clk),.reset(!rst_n || !ena),.start(start_req && !start_prev),
 .load(cmd==3),.addr(address),.instruction({ui_in,low_byte}),.pins_in(uio_in[3:0]),
 .pins_out(out_p),.pins_oe(oe_p),.sampled(sampled),.busy(busy),.error(error),.received(received));
 assign uio_out={3'b0,busy,out_p};
 assign uio_oe={3'b0,(ena && rst_n),oe_p & {4{ena && rst_n}}};
 // Busy on uio_out[4], always driven when enabled.
 // When idle, ui_in[0] selects status instead of receive data.
 assign uo_out=(!busy && cmd==0 && ui_in[0]) ? {6'b0,error,busy} : received;
endmodule
