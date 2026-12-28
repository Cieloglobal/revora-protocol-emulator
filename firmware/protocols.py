# SPDX-License-Identifier: Apache-2.0
# Instruction-level model; not HDL simulation.
def run(p, source):
    out=oe=rx=0; trace=[]; cycle=0
    for w in p:
        op=w>>12; cycle+=1
        if op==0: break
        if op==1: out=w&15
        elif op==2: oe=w&15
        elif op==3: cycle+=w&4095
        elif op==7: rx=((rx<<1)|next(source))&255
        else: raise ValueError(op)
        trace.append((cycle,out,oe))
    assert len(p)<=256
    return trace,rx

def uart_tx(byte, period=16):
    # Each output instruction followed by delay; exact period = delay+2.
    assert 2<=period<=4097
    p=[0x1001,0x2001,0x3000|(period-2)]
    for bit in [0]+[(byte>>i)&1 for i in range(8)]+[1]:
        p += [0x1000|bit,0x3000|(period-2)]
    return p+[0]

def i2c_write(address, byte):
    # SDA=0, SCL=1; open drain. ACK captured but not acted upon.
    p=[0x1000,0x2000,0x3002,0x2001,0x3002,0x2003]
    for value in [address<<1,byte]:
        for i in range(7,-1,-1):
            low=0 if value&(1<<i) else 1
            p += [0x2002|low,0x3002,0x2000|low,0x3002,0x2002|low]
        p += [0x2002,0x3002,0x2000,0x3002,0x7000,0x2002]
    return p+[0x2003,0x3002,0x2001,0x3002,0x2000,0]

if __name__=='__main__':
    for b in range(256):
        t,_=run(uart_tx(b),iter(()))
        # output writes alternate with delay after initial setup
        writes=t[3::2]
        assert [o for _,o,_ in writes]==[0]+[(b>>i)&1 for i in range(8)]+[1]
        assert all(y[0]-x[0]==16 for x,y in zip(writes,writes[1:]))
    print('PASS 256 UART TX byte waveform cases')
    for b in range(256):
        for a in (8,42,119):
            for ack in (0,1):
                t,r=run(i2c_write(a,b),iter([ack,ack]))
                rising=[int(not(y[2]&1)) for x,y in zip(t,t[1:]) if x[2]&2 and not y[2]&2]
                expected=[(v>>i)&1 for v in (a<<1,b) for i in range(7,-1,-1)]
                assert rising[:18]==expected[:8]+[1]+expected[8:]+[1]
                assert all(o==0 for _,o,_ in t) and r==3*ack
    print('PASS 1536 I2C write waveform / scripted ACK cases')
