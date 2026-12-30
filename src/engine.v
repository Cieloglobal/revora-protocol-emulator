// SPDX-License-Identifier: Apache-2.0
// Standalone experimental protocol sequencer; no REVORA R2 dependencies.
module engine(input wire clk, reset, start, load, input wire [7:0] addr,
 input wire [15:0] instruction, input wire [3:0] pins_in,
 output reg [3:0] pins_out, pins_oe, sampled, output reg busy, output reg error, output reg [7:0] received);
 integer slot;
 reg [15:0] program_mem [0:255];
 reg [7:0] pc;
 reg [255:0] valid;
 reg [15:0] watchdog;
 reg [11:0] delay_count;
 wire [15:0] op = program_mem[pc];
 always @(posedge clk) begin
 if(reset) begin
   // Clear the instruction data as well as the validity bitmap so that
   // unwritten words cannot propagate X through the mapped read mux.
   for (slot=0; slot<256; slot=slot+1) begin
     program_mem[slot] <= 16'h0000;
   end
   valid<=0; watchdog<=0; pc<=0; delay_count<=0; busy<=0; error<=0; pins_out<=0; pins_oe<=0; sampled<=0; received<=0; end
 else if(!busy) begin
 if(load) begin program_mem[addr]<=instruction; valid[addr]<=1; end
 else if(start && valid[0]) begin watchdog<=0; pc<=0; delay_count<=0; error<=0; received<=0; sampled<=0; pins_out<=0; pins_oe<=0; busy<=1; end
 else if(start) error<=1;
 end else if(watchdog==16'hffff) begin error<=1; busy<=0; pins_oe<=0; end
 else begin
 watchdog<=watchdog+1'b1;
 if(delay_count!=0) delay_count<=delay_count-1'b1;
 else if(!valid[pc]) begin error<=1; busy<=0; pins_oe<=0; end
 else begin
 pc<=pc+1'b1;
 case(op[15:12])
 4'h0: begin busy<=0; pins_oe<=0; end
 4'h1: pins_out<=op[3:0];
 4'h2: pins_oe<=op[3:0];
 4'h3: delay_count<=op[11:0];
 4'h4: sampled<=pins_in;
 4'h8: received<={pins_in[op[1:0]],received[7:1]};
 4'h9: if(pins_in[op[9:8]]==op[10]) pc<=op[7:0];
 4'ha: begin error<=1; busy<=0; pins_oe<=0; end
 4'h7: received<={received[6:0],pins_in[op[1:0]]};
 4'h5: pc<=op[7:0];
 4'h6: if((pins_in & op[7:4])== (op[11:8] & op[7:4])) pc<={4'b0000,op[3:0]};
 default: begin error<=1; busy<=0; pins_oe<=0; end
 endcase
 end
 end
 end
endmodule
