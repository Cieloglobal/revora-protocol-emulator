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
