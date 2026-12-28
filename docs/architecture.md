# Architecture and host interface (experimental)

The engine is a single programmable 16-bit instruction sequencer with 256 instruction slots addressed by an eight-bit program counter, four input/output signals, per-pin output enables, an eight-bit receive register and a watchdog. Instruction memory validity is reset; the host must load a program before each new power-up. The host chooses an address with command 01, loads the low byte using command 10, then writes the high byte using command 11, one rising clock edge per command. Command 00 with start asserted begins execution on the rising edge of start. Busy is driven on uio[4]. uio[0:3] are programmable pins; pin direction is controlled by instructions. When idle, command 00 and ui[0]=1 expose error/busy on uo[1:0]; otherwise uo exposes the receive byte.

Instruction format: high nibble is opcode, remaining bits are operands.

| Opcode | Operation |
|---|---|
| 0 | Halt, release pin output enables |
| 1 | Set four output bits from bits 3:0 |
| 2 | Set four output enables from bits 3:0 |
| 3 | Delay count from bits 11:0 |
| 4 | Sample four input bits |
| 5 | Absolute jump to bits 7:0 |
| 6 | Masked compare/branch; mask bits 7:4, expected bits 11:8, target bits 3:0 |
| 7 | Shift receive register left, append selected input pin (bits 1:0) |
| 8 | Shift receive register right, append selected input pin (bits 1:0) |
| 9 | Branch to bits 7:0 if input selected by bits 9:8 equals bit 10 |
| A | Error halt, release output enables |
| B–F | Invalid opcode; error halt |

Delay instruction takes its own cycle plus the configured delay cycles. Branching and watchdog timing should be verified at RTL. The separate Python examples generate instruction lists that may be loaded through the host command interface. UART transmit/receive and I2C write/read examples are in firmware/protocols.py and firmware/rx_examples.py. The I2C examples use open-drain output-enable changes; clock stretching, arbitration and electrical constraints have not been qualified. SPI example is in firmware/spi_example.py; mode 0 only. These are reference demonstrations, not board-qualified implementations.

## Verification gate
1. Run directed RTL tests and add waveform comparison against reference cases, including wrapper command sequencing, reset/deselection, watchdog, SCL/SDA release and SPI sampling.
2. Perform generic synthesis, then official IHP template synthesis and physical design.
3. Verify mapped cell area, routed timing, GDS and official precheck results.
4. Record actual tool versions, reports, exact revision and failures; do not claim sign-off from Python tests.
5. Review source provenance and maintain the R2 IP separation before publication.
