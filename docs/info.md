## How it works

A programmable four-pin sequencer executes 16-bit instructions loaded into a 256-word program store. It supports output and output-enable control, sampling, receive shifts, delays, branches, and controlled halt. See [architecture.md](architecture.md) for the complete instruction encoding.

## How to test

Enable the design and assert reset. Set the command on uio[7:6] and host data on ui[7:0]: 01 sets the address, 10 loads the low byte, 11 writes the high byte. Pulse uio[5] with command 00 to start. uio[4] indicates busy; uo returns receive data or, when idle and ui[0] is high, status. Run the repository test suite for directed examples.

## External hardware

A host controller or testbench provides the clock and loads program words. External pull-ups are necessary for open-drain use; electrical interoperability is not yet verified.
