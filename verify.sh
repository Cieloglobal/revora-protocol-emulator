#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 firmware/protocols.py
python3 firmware/rx_examples.py
python3 firmware/spi_example.py
command -v iverilog >/dev/null || { echo 'BLOCKED: Icarus Verilog not installed'; exit 2; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
iverilog -g2012 -s tb -o "$tmp/engine" src/engine.v test/tb_engine.v
vvp "$tmp/engine"
iverilog -g2012 -s tb_wrapper -o "$tmp/wrapper" src/engine.v src/tt_wrapper.v test/tb_wrapper.v
vvp "$tmp/wrapper"
command -v yosys >/dev/null || { echo 'BLOCKED: Yosys not installed'; exit 2; }
yosys -p 'read_verilog src/engine.v src/tt_wrapper.v; synth -top tt_um_revora_protocol_engine; check -assert; stat'
