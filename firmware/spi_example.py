# SPDX-License-Identifier: Apache-2.0
# SPI mode 0, MSB-first, pin 0 MOSI, pin 1 CLK, pin 2 CS_n, pin 3 MISO.
# Reference-model exercise only; not RTL or electrical validation.
from rx_examples import execute

def transfer(byte, hold=4):
    assert 0 <= byte <= 255 and 1 <= hold <= 4095
    delay = 0x3000 | hold
    p = [0x1004, 0x2007, delay, 0x1000, delay]
    for bit in range(7,-1,-1):
        data = (byte >> bit) & 1
        p += [0x1000 | data, delay, 0x1002 | data, delay, 0x7003, 0x1000 | data, delay]
    return p + [0x1004, delay, 0]

def check():
    for tx in range(256):
        for rx in (0x00, 0xa5, 0xff, tx):
            program = transfer(tx)
            cycle = 0
            samples = set()
            for op in program:
                if op >> 12 == 7: samples.add(cycle)
                cycle += 1 + ((op & 4095) if op >> 12 == 3 else 0)
            assert len(samples) == 8
            source = iter((rx >> i) & 1 for i in range(7,-1,-1))
            def pins(c, out, oe):
                if c in samples:
                    assert out & 2 and not out & 4 and oe == 7
                    return next(source) << 3
                return 0
            actual, status, _ = execute(program, pins)
            assert actual == rx and status == 0
            writes = [op & 15 for op in program if op >> 12 == 1]
            assert [o & 1 for o in writes if o & 2] == [(tx >> i) & 1 for i in range(7,-1,-1)]
    print("PASS 1024 SPI mode-0 TX/RX reference-model cases")

if __name__ == "__main__":
    check()
