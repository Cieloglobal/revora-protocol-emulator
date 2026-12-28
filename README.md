# REVORA Protocol Engine — Jane Street candidate

This standalone programmable protocol-emulator design is specifically for the Jane Street 2027 ASIC competition. Apache-2.0 covers only the competition repository. Proprietary REVORA R2 RTL, SDK, architecture, and private credentials are not included.

## Design and status

An IHP CMOS5L 8x4 tile candidate using the official Tiny Tapeout template. Clock target: 10 MHz (not yet validated). Architecture and instruction encoding: [docs/architecture.md](docs/architecture.md). Python programs in firmware/ generate sample instructions and run reference simulations for UART, SPI and I2C. Python checks are not RTL or physical verification.

Run `bash verify.sh` locally with Python 3, Icarus Verilog and Yosys. The official test workflow runs the wrapper cocotb test; the GDS workflow runs physical implementation, precheck and gate-level testing. Do not claim tapeout readiness or submit until the exact commit passes these checks.

## AI assistance

AI was used in initial RTL and test drafting, reference examples, documentation, metadata and review. Independent simulation and physical-flow evidence is required.
