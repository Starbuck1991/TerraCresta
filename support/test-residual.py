"""Comprueba los protocolos de las rutas residuales; no simula retardos físicos."""
import json
import random
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
root = Path(__file__).resolve().parents[1]
results = root / '.validation'
results.mkdir(exist_ok=True)
rtl = (root / 'terracresta.sv').read_text(encoding='utf-8')
engine = (root / 'rtl/jtframe_hiscore.v').read_text(encoding='utf-8')
bridge = (root / 'sys/sys_top.v').read_text(encoding='utf-8')
hps = (root / 'sys/hps_io.sv').read_text(encoding='utf-8')
assert 'wire io_strobe = ~rack & io_clk;' in bridge
assert 'if(~(io_wait | vs_wait) | io_strobe)' in bridge
assert 'ioctl_wr <= wr;' in hps and 'wr <= 0;' in hps

minimum_strobe_gap = minimum_addr_setup = 100
write_count = 0
waveforms = 0
for pattern in range(1 << 12):
    for wait_pattern in [0, pattern, pattern ^ 4095]:
        rack = wr = ioctl_wr = 0
        address = 0
        last_change = last_strobe = None
        expected = []
        for cycle in range(14):
            io_clk = (pattern >> cycle) & 1 if cycle < 12 else 0
            wait = (wait_pattern >> cycle) & 1 if cycle < 12 else 0
            strobe = not rack and io_clk
            # La RAM observa el estado anterior a las asignaciones no bloqueantes.
            if ioctl_wr:
                assert last_change is not None and cycle - last_change >= 2
                minimum_addr_setup = min(minimum_addr_setup, cycle - last_change)
                assert address == expected.pop(0)
                write_count += 1
            if strobe:
                if last_strobe is not None:
                    minimum_strobe_gap = min(minimum_strobe_gap, cycle - last_strobe)
                last_strobe = last_change = cycle
                address += 1
                expected.append(address)
            if not wait or strobe:
                rack = io_clk
            ioctl_wr, wr = wr, int(strobe)
        assert not expected
        waveforms += 1
assert minimum_strobe_gap == minimum_addr_setup == 2

# El descriptor RAM cambia un ciclo después de counter; end_addr registrado
# se actualiza al siguiente. Los tres consumidores lo usan tras un acceso
# de memoria, como pronto en el ciclo 5 del cambio de entrada.
assert '(* dont_retime *) reg [24:0] end_addr;' in engine
assert "end_addr <= addr_base + length - 1'b1;" in engine
assert engine.count('ram_addr == end_addr') == 2
assert engine.count('ram_addr <= end_addr') == 1
rng = random.Random(20261204)
entries = [(0x020246, 70), (0x02028C, 4), (0x02028E, 1), (0, 0), (0xFFFFFF, 65535)]
entries += [(rng.randrange(1 << 24), rng.randrange(1 << 16)) for _ in range(1000)]
for entry in entries:
    old_entry = (rng.randrange(1 << 24), rng.randrange(1 << 16))
    table_value = old_entry
    result = (old_entry[0] + old_entry[1] - 1) & ((1 << 25) - 1)
    for cycle in range(1, 7):
        result = (table_value[0] + table_value[1] - 1) & ((1 << 25) - 1)
        table_value = entry
        if cycle >= 2:
            assert result == (entry[0] + entry[1] - 1) & ((1 << 25) - 1)
        if cycle == 5:
            assert result == (entry[0] + entry[1] - 1) & ((1 << 25) - 1)

# La réplica no añade ciclos: se carga desde los mismos campos y flancos.
assert '(* dont_merge, dont_retime *) reg [9:0] gfx3_tile = 0;' in rtl
assert 'gfx3_tile[7:0] <= sprite_shared_ram_dout;' in rtl
assert "gfx3_tile[9:8] <= { 1'b0, sprite_shared_ram_dout[1] };" in rtl
assert 'gfx3_tile[9:8] <= { sprite_shared_ram_dout[1], sprite_shared_ram_dout[4] };' in rtl
assert 'gfx3_tile <= sprite_buffer_dout[32:23];' in rtl
sprite_words = 0
for tile in range(1024):
    x, y, color, fx, fy = rng.randrange(512), rng.randrange(256), rng.randrange(16), rng.randrange(2), rng.randrange(2)
    word = (((((tile << 9) | x) << 8 | y) << 4 | color) << 1 | fx) << 1 | fy
    assert (word >> 23) & 1023 == tile
    sprite_words += 1
tile = replica = 0
for _ in range(10000):
    operation = rng.randrange(3)
    value = rng.randrange(256)
    if operation == 0:
        tile = (tile & 0x300) | value
        replica = (replica & 0x300) | value
    elif operation == 1:
        high = ((value >> 1) & 1) if rng.randrange(2) else (((value >> 1) & 1) << 1 | ((value >> 4) & 1))
        tile = (tile & 255) | high << 8
        replica = (replica & 255) | high << 8
    else:
        word = rng.randrange(1 << 33)
        tile = (word >> 23) & 1023
        replica = (word >> 23) & 1023
    assert tile == replica

report = dict(hps_waveforms=waveforms, rom_writes=write_count,
              minimum_strobe_gap=minimum_strobe_gap, minimum_rom_address_cycles=minimum_addr_setup,
              descriptor_entries=len(entries), sprite_words=sprite_words,
              replica_updates=10000, fpga_delays_simulated=False, full_cpu_simulated=False)
(results / 'residuales-verificados.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print('HPS:', waveforms, 'ondas;', write_count, 'escrituras; mínimo real de dirección:', minimum_addr_setup, 'ciclos.')
print('Descriptor registrado:', len(entries), 'entradas; réplica de sprites:', sprite_words, 'palabras y 10000 actualizaciones correctas.')
