# SPDX-License-Identifier: Apache-2.0
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

@cocotb.test()
async def host_program_and_receive(dut):
    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start())
    async def tick():
        await RisingEdge(dut.clk)
        await Timer(10, unit="ns")
    async def command(cmd, data):
        dut.uio_in.value = cmd << 6
        dut.ui_in.value = data
        await tick()
    for _ in range(4):
        await tick()
    dut.rst_n.value = 1
    # Drive pin 0 and read pin 1 into receive register.
    program = [0x1001, 0x2001, 0x7001, 0x0000]
    for i, word in enumerate(program):
        await command(1, i)
        await command(2, word & 255)
        await command(3, word >> 8)
    dut.ui_in.value = 0
    dut.uio_in.value = 0x22
    await tick()
    assert int(dut.uio_out.value) & 16
    await tick()
    assert int(dut.uio_out.value) & 1
    await tick()
    assert int(dut.uio_oe.value) & 1
    await tick()
    assert int(dut.uo_out.value) == 1
    await tick()
    assert not (int(dut.uio_out.value) & 16)
    assert not (int(dut.uio_oe.value) & 1)
    for _ in range(3):
        await tick()
        assert not (int(dut.uio_out.value) & 16)
    dut.ena.value = 0
    await tick()
    assert int(dut.uio_oe.value) == 0

# End-to-end tests through the TT wrapper, driving external pins rather than
# accessing the internal program counter or forcing registers. Designed to run
# against both RTL and the Tiny Tapeout gate-level netlist.
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "firmware"))
from protocols import uart_tx, i2c_write
from rx_examples import uart_rx, i2c_read
from spi_example import transfer

class Host:
    def __init__(self, dut):
        self.d = dut
    async def init(self):
        self.d.ena.value = 1
        self.d.rst_n.value = 0
        self.d.ui_in.value = 0
        self.d.uio_in.value = 0
        cocotb.start_soon(Clock(self.d.clk, 100, unit="ns").start())
        for _ in range(4):
            await self.tick()
        self.d.rst_n.value = 1
        await self.tick()
    async def tick(self):
        await RisingEdge(self.d.clk)
        await Timer(20, unit="ns")
    async def load(self, words):
        assert len(words) <= 256
        self.d.uio_in.value = 0
        await self.tick()
        for i, w in enumerate(words):
            for cmd, b in ((1, i), (2, w & 255), (3, w >> 8)):
                self.d.uio_in.value = cmd << 6
                self.d.ui_in.value = b
                await self.tick()
        self.d.uio_in.value = 0
        self.d.ui_in.value = 0
        await self.tick()
    async def start(self, pins=0):
        self.d.uio_in.value = 0x20 | pins
        await self.tick()
        assert self.busy
    @property
    def busy(self):
        return bool(int(self.d.uio_out.value) & 16)
    @property
    def out(self):
        return int(self.d.uio_out.value) & 15
    @property
    def oe(self):
        return int(self.d.uio_oe.value) & 15
    async def step(self, pins=0):
        self.d.uio_in.value = pins
        await self.tick()
    async def result(self):
        assert not self.busy
        assert self.oe == 0
        rx = int(self.d.uo_out.value)
        self.d.ui_in.value = 1
        await self.tick()
        err = (int(self.d.uo_out.value) >> 1) & 1
        self.d.ui_in.value = 0
        await self.tick()
        return rx, err

@cocotb.test()
async def uart_rtl(dut):
    h = Host(dut)
    await h.init()
    for byte in (0x00, 0xff, 0x55, 0xa6):
        await h.load(uart_tx(byte, 16))
        await h.start()
        wave = []
        for _ in range(200):
            await h.step()
            if h.oe & 1:
                wave.append(h.out & 1)
            if not h.busy:
                break
        assert not h.busy
        first = wave.index(0)
        bits = [wave[first + 8 + 16*i] for i in range(10)]
        assert bits == [0] + [(byte >> i) & 1 for i in range(8)] + [1], (byte, bits)
        assert all(wave[first+16*i:first+16*(i+1)] == [v]*16 for i,v in enumerate(bits)), (byte, wave)
        assert (await h.result())[1] == 0
    for byte, stop in ((0x00,1),(0xff,1),(0x96,1),(0xa5,0)):
        await h.load(uart_rx(16))
        await h.start(1)
        bits = [0]+[(byte >> i)&1 for i in range(8)]+[stop]
        for c in range(200):
            await h.step(1 if c < 5 else bits[min((c-5)//16,9)])
            if not h.busy:
                break
        assert await h.result() == (byte, int(not stop)), (byte,stop)

@cocotb.test()
async def spi_mode0_rtl(dut):
    h = Host(dut)
    await h.init()
    for tx, rx in ((0x00,0xff),(0xff,0x00),(0xa5,0x69),(0x96,0xc3)):
        await h.load(transfer(tx))
        await h.start()
        rising = []
        index = 0
        prev_clk = 0
        prev_selected = False
        selection_seen = False
        for _ in range(500):
            miso = ((rx >> (7-min(index,7))) & 1) << 3
            await h.step(miso)
            selected = (h.oe & 4) != 0 and not (h.out & 4)
            clk = (h.out >> 1) & 1
            if selected:
                selection_seen = True
                assert h.oe == 7
                if not prev_clk and clk:
                    rising.append(h.out & 1)
                if prev_selected and prev_clk and not clk:
                    index += 1
            prev_clk, prev_selected = clk, selected
            if not h.busy:
                break
        assert selection_seen and index == 8
        assert rising == [(tx>>i)&1 for i in range(7,-1,-1)], rising
        assert await h.result() == (rx, 0)

# Pull-ups represented by logic-high when neither driver pulls low.
# A simple synchronous slave responds on the ninth clock and (for read)
# drives the next eight data bits, changing SDA only while SCL is low.
async def i2c_bus(h, read=False, data=0, nack=False):
    rises = []
    starts = stops = 0
    prev_scl = prev_sda = 1
    slave_low = False
    for _ in range(1200):
        sda = int(not ((h.oe & 1) or slave_low))
        scl = int(not (h.oe & 2))
        await h.step(sda | (scl<<1))
        assert not (h.out & h.oe & 3), "master actively drove I2C high"
        new_scl = int(not (h.oe & 2))
        new_sda = int(not ((h.oe & 1) or slave_low))
        if prev_scl and new_scl:
            if prev_sda and not new_sda:
                starts += 1
            if not prev_sda and new_sda:
                stops += 1
        if not prev_scl and new_scl:
            rises.append(new_sda)
        # Slave changes SDA only during the low clock phase.
        if not new_scl:
            n = len(rises)
            if read:
                slave_low = (n == 8 and not nack) or (not nack and 9 <= n < 17 and not (data & (1 << (16-n))))
            else:
                slave_low = n in (8,17) and not nack
        prev_scl, prev_sda = new_scl, int(not ((h.oe & 1) or slave_low))
        if not h.busy:
            break
    assert not h.busy and starts >= 1 and stops >= 1, (starts,stops,rises)
    return rises

@cocotb.test()
async def i2c_open_drain_rtl(dut):
    h = Host(dut)
    await h.init()
    for address, byte, nack in ((0x2a,0x96,False),(0x08,0xff,True)):
        await h.load(i2c_write(address,byte))
        await h.start(3)
        rises = await i2c_bus(h, nack=nack)
        expected = [(v>>i)&1 for v in (address<<1,byte) for i in range(7,-1,-1)]
        assert rises[:18] == expected[:8]+[int(nack)]+expected[8:]+[int(nack)], rises
        assert await h.result() == (3*int(nack), 0)
    for address, byte, nack in ((0x2a,0x69,False),(0x77,0xa5,False),(0x08,0,True)):
        await h.load(i2c_read(address))
        await h.start(3)
        rises = await i2c_bus(h, read=True, data=byte, nack=nack)
        expected = [((address<<1|1)>>i)&1 for i in range(7,-1,-1)]
        assert rises[:9] == expected+[int(nack)], rises
        if not nack:
            assert rises[9:18] == [(byte>>i)&1 for i in range(7,-1,-1)]+[1], rises
        assert await h.result() == ((byte,0) if not nack else (0,1))
