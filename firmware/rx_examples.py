# SPDX-License-Identifier: Apache-2.0
# Independent instruction-level model; not RTL simulation.
def execute(p, pin):
    pc=rx=out=oe=cycle=0
    for _ in range(65536):
        w=p[pc]; pc+=1; op=w>>12
        v=pin(cycle,out,oe)
        if op in (0,10): return rx,op,cycle
        if op==1: out=w&15
        elif op==2: oe=w&15
        elif op==3: cycle+=w&4095
        elif op==7: rx=((rx<<1)|((v>>(w&3))&1))&255
        elif op==8: rx=(rx>>1)|(((v>>(w&3))&1)<<7)
        elif op==9:
            if ((v>>((w>>8)&3))&1)==((w>>10)&1): pc=w&255
        else: raise ValueError(w)
        cycle+=1
    raise TimeoutError()
def uart_rx(period=16):
    # Wait for low start; sample start midpoint, then eight LSB-first bits.
    assert 8<=period<=4096
    p=[0x9400,0x3000|(period//2-2),0x9400,0x3000|(period-2)]
    for _ in range(8): p += [0x8000,0x3000|(period-2)]
    p += [0x9400|21,0xa000,0]
    # Stop branch target is the final HALT.
    p[-3]=0x9400|(len(p)-1)
    return p
def i2c_read(address):
    p=[0x1000,0x2000,0x3002,0x2001,0x3002,0x2003]
    for i in range(7,-1,-1):
        low=0 if ((address<<1|1)>>i)&1 else 1
        p += [0x2002|low,0x3002,0x2000|low,0x3002,0x2002|low]
    p += [0x2002,0x3002,0x2000,0x3002]
    branch=len(p); p += [0x9400,0x2002]
    for _ in range(8): p += [0x2000,0x3002,0x7000,0x2002,0x3002]
    # Master NACK then STOP; address NACK branches to STOP and error halt.
    p += [0x2000,0x3002,0x2002,0x2003,0x3002,0x2001,0x3002,0x2000,0]
    error=len(p); p += [0x2003,0x3002,0x2001,0x3002,0x2000,0xa000]
    p[branch]|=error
    return p
if __name__=='__main__':
    for b in range(256):
        for stop in (0,1):
            bits=[0]+[(b>>i)&1 for i in range(8)]+[stop]
            def pin(c,o,e): return 1 if c<5 else bits[min((c-5)//16,9)]
            r,status,_=execute(uart_rx(),pin)
            assert r==b and status==(0 if stop else 10),(b,stop,r,status)
    print('PASS 512 UART RX reference cases including framing errors')
    for a in (8,42,119):
        p=i2c_read(a)
        for b in range(256):
            for nack in (0,1):
                # Scripted slave values at branch/sample cycles, not electrical simulation.
                vals=iter([nack]+[(b>>i)&1 for i in range(7,-1,-1)])
                sample_cycles=set(); c=0
                for w in p:
                    if w>>12 in (7,9): sample_cycles.add(c)
                    c+=1+((w&4095) if w>>12==3 else 0)
                def pin(c,o,e): return next(vals) if c in sample_cycles else 0
                r,status,_=execute(p,pin)
                assert status==(10 if nack else 0) and (nack or r==b)
    print('PASS 1536 I2C read reference cases including address NACK')
