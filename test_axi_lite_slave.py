import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


async def reset_dut(dut):
	dut.arstn.value = 0
	dut.s_axi_awaddr.value = 0
	dut.s_axi_awvalid.value = 0
	dut.s_axi_wdata.value = 0
	dut.s_axi_wstrb.value = 0
	dut.s_axi_wvalid.value = 0
	dut.s_axi_bready.value = 0
	dut.s_axi_araddr.value = 0
	dut.s_axi_arvalid.value = 0
	dut.s_axi_rready.value = 0
	for _ in range(3):
		await RisingEdge(dut.aclk)
	dut.arstn.value = 1
	await RisingEdge(dut.aclk)


async def axi_write(dut, addr, data, wstrb=0xF, delay_w=0, hold_bready=0):
	"""Performs an AXI4-Lite write transaction with configurable channel skew and BREADY backpressure."""
	await FallingEdge(dut.aclk)
	dut.s_axi_awaddr.value = addr
	dut.s_axi_awvalid.value = 1

	if delay_w == 0:
		dut.s_axi_wdata.value = data
		dut.s_axi_wstrb.value = wstrb
		dut.s_axi_wvalid.value = 1

	aw_done = False
	w_done = False
	cycles = 0

	while not (aw_done and w_done):
		await RisingEdge(dut.aclk)
		if not aw_done and int(dut.s_axi_awready.value) == 1:
			aw_done = True
		if (delay_w == 0 or cycles >= delay_w) and not w_done and int(dut.s_axi_wready.value) == 1:
			w_done = True

		await FallingEdge(dut.aclk)
		if aw_done:
			dut.s_axi_awvalid.value = 0
		if w_done:
			dut.s_axi_wvalid.value = 0

		cycles += 1
		if delay_w > 0 and cycles == delay_w and not w_done:
			dut.s_axi_wdata.value = data
			dut.s_axi_wstrb.value = wstrb
			dut.s_axi_wvalid.value = 1

	# Wait for BVALID
	while int(dut.s_axi_bvalid.value) == 0:
		await RisingEdge(dut.aclk)

	# Optional backpressure on B channel
	for _ in range(hold_bready):
		assert int(dut.s_axi_bvalid.value) == 1, "BVALID dropped prematurely during backpressure!"
		await RisingEdge(dut.aclk)

	await FallingEdge(dut.aclk)
	dut.s_axi_bready.value = 1
	await RisingEdge(dut.aclk)
	bresp = int(dut.s_axi_bresp.value)
	await FallingEdge(dut.aclk)
	dut.s_axi_bready.value = 0

	assert bresp == 0, f"Expected OKAY (00) BRESP, got {bresp}"


async def axi_read(dut, addr, hold_rready=0):
	"""Performs an AXI4-Lite read transaction with optional RREADY backpressure."""
	await FallingEdge(dut.aclk)
	dut.s_axi_araddr.value = addr
	dut.s_axi_arvalid.value = 1
	while True:
		await RisingEdge(dut.aclk)
		if int(dut.s_axi_arready.value) == 1:
			break

	await FallingEdge(dut.aclk)
	dut.s_axi_arvalid.value = 0

	# Wait for RVALID
	while int(dut.s_axi_rvalid.value) == 0:
		await RisingEdge(dut.aclk)

	# Optional backpressure on R channel
	for _ in range(hold_rready):
		assert int(dut.s_axi_rvalid.value) == 1, "RVALID dropped prematurely during backpressure!"
		await RisingEdge(dut.aclk)

	await FallingEdge(dut.aclk)
	dut.s_axi_rready.value = 1
	await RisingEdge(dut.aclk)
	rdata = int(dut.s_axi_rdata.value)
	rresp = int(dut.s_axi_rresp.value)
	await FallingEdge(dut.aclk)
	dut.s_axi_rready.value = 0

	assert rresp == 0, f"Expected OKAY (00) RRESP, got {rresp}"
	return rdata


@cocotb.test()
async def test_axi_lite_slave_full_suite(dut):
	"""Verifies simultaneous/skewed writes, byte strobes (WSTRB), reads, and handshake backpressure."""
	cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
	await reset_dut(dut)

	# 1. Verify reset state of all 4 registers
	for offset in [0x0, 0x4, 0x8, 0xC]:
		val = await axi_read(dut, offset)
		assert val == 0, f"Reset failed at 0x{offset:X}: expected 0, got 0x{val:08X}"

	# 2. Simultaneous AW + W writes across all 4 registers
	test_vectors = {
		0x0: 0xDEAD_BEEF,
		0x4: 0xCAFE_BABE,
		0x8: 0x1234_5678,
		0xC: 0xA5A5_5A5A,
	}
	for addr, data in test_vectors.items():
		await axi_write(dut, addr, data, wstrb=0xF, delay_w=0)

	for addr, expected in test_vectors.items():
		got = await axi_read(dut, addr)
		assert got == expected, f"Mismatch at 0x{addr:X}: expected 0x{expected:08X}, got 0x{got:08X}"

	# 3. Skewed transaction (AW arrives 3 cycles before W) + BREADY/RREADY backpressure
	await axi_write(dut, 0x4, 0x1122_3344, wstrb=0xF, delay_w=3, hold_bready=2)
	got = await axi_read(dut, 0x4, hold_rready=2)
	assert got == 0x1122_3344, f"Skewed write mismatch: got 0x{got:08X}"

	# 4. Byte strobe (WSTRB) partial byte updates on register 0x8 (currently 0x12345678)
	await axi_write(dut, 0x8, 0x0000_00FF, wstrb=0b0001)  # overwrite byte 0 -> 0x123456FF
	await axi_write(dut, 0x8, 0xAA00_0000, wstrb=0b1000)  # overwrite byte 3 -> 0xAA3456FF
	got_strb = await axi_read(dut, 0x8)
	assert got_strb == 0xAA34_56FF, f"WSTRB failed: expected 0xAA3456FF, got 0x{got_strb:08X}"
