import cocotb
from cocotb.triggers import Timer


async def tick(dut):
    dut.clk.value = 0
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(5, unit="ns")


@cocotb.test()
async def register_resets_captures_and_holds(dut):
    dut.reset.value = 1
    dut.enable.value = 1
    dut.data_in.value = 0xA5
    await tick(dut)
    assert int(dut.data_out.value) == 0, "reset must override enable"

    dut.reset.value = 0
    await tick(dut)
    assert int(dut.data_out.value) == 0xA5, "enabled register must capture data"

    dut.enable.value = 0
    dut.data_in.value = 0x3C
    await tick(dut)
    assert int(dut.data_out.value) == 0xA5, "disabled register must hold its value"

    dut.enable.value = 1
    await tick(dut)
    assert int(dut.data_out.value) == 0x3C, "register must capture a second value"

    dut.reset.value = 1
    await tick(dut)
    assert int(dut.data_out.value) == 0, "reset must clear the captured value"
