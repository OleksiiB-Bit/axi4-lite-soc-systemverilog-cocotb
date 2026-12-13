# AMBA AXI4-Lite Bus Fabric & RISC-V SoC

Synthesizable **ARM AMBA AXI4-Lite** bus infrastructure and **RISC-V (RV32I)** System-on-Chip (SoC) integration in **SystemVerilog (IEEE 1800-2012)**, verified with **Cocotb (Python)** and **Icarus Verilog**.

![AMBA AXI4-Lite 5-Channel Handshake](docs/axi4_lite_demo.gif)

## Architecture Roadmap & Modules

- [x] **`axi_lite_slave.sv`**: 4×32-bit memory-mapped AXI4-Lite Slave register bank (`0x0`–`0xC`) with independent 5-channel `VALID/READY` handshakes, decoupled write buffering, `WSTRB` byte-lane masking, and backpressure retention.
- [ ] **`riscv_axi_master.sv`**: AXI4-Lite Master bridge adapting the RV32I CPU memory interface to 5-channel AXI transactions.
- [ ] **`axi_lite_interconnect.sv`**: Address-decoded AXI4-Lite bus crossbar (`1 Master × N Slaves`).
- [ ] **`riscv_soc_top.sv`**: Full SoC integration combining the RV32I core, instruction/data memory, and AXI4-Lite peripherals.

## How to Run
make clean && make
