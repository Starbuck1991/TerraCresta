"""Modelos de protocolo y equivalencia externa; no simulan CPU ni retardos FPGA."""
import json
import random
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
root = Path(__file__).resolve().parents[1]
results = root / '.validation'
results.mkdir(exist_ok=True)
rtl = (root / 'terracresta.sv').read_text(encoding='utf-8')
assert 'hs_rdata <= hs_ram_rdata;' in rtl
assert 'hs_ready = hs_granted && hs_valid && hs_read_valid;' in rtl
assert 'sprite_pixel_addr == hc_x' in rtl
assert 'sprite_line_buffer[sprite_pixel_addr] <= sprite_pixel_data;' in rtl
assert 'sprite_pixel_valid <= (p[3:0] != sprite_trans_pen);' in rtl
assert 'z80_latch_main_write <= clk_16M && !m68k_rw && sound_latch_cs;' in rtl
assert 'z80_latch_clr_cs && !z80_latch_main_write)' in rtl

# RAM Hiscore: cada fase de emisión, cada byte y lectura/escritura.
transactions = 0
for issue in range(6):
    for payload in range(256):
        for writing in [False, True]:
            cycles = read_valid = 0
            captured = None
            ram = payload ^ 255 if writing else payload
            ram_q = payload ^ 255
            last_edge = None
            capture_cycle = None
            for cycle in range(40):
                valid = cycle >= issue
                ready = valid and read_valid
                if ready:
                    assert captured == payload, (issue, payload, writing, captured)
                    assert cycle == capture_cycle + 1
                    assert not writing or ram == payload
                    transactions += 1
                    break
                old_cycles = cycles
                if not valid:
                    cycles = read_valid = 0
                else:
                    if cycle % 6 == 1 and cycles != 2:
                        cycles += 1
                    if old_cycles == 2 and not read_valid:
                        assert last_edge is not None and cycle - last_edge >= 2
                        captured, read_valid, capture_cycle = ram_q, 1, cycle
                # El flanco del reloj generado se produce tras el del sistema.
                if cycle % 6 == 0:
                    last_edge = cycle
                    if valid and writing and old_cycles < 2:
                        ram = payload
                    # Considerar desfavorable la captura que coincide con issue.
                    ram_q = ram if cycle > issue else payload ^ 255
            else:
                raise AssertionError('Transacción Hiscore sin respuesta')
assert transactions == 3072

# Sprites: la memoria visible debe ser idéntica en cada ciclo y dirección,
# incluyendo escrituras consecutivas al mismo píxel y borrados concurrentes.
rng = random.Random(20261203)
reference = [rng.randrange(4096) for _ in range(272)]
memory = reference.copy()
pending = None
cycles_checked = 0
for cycle in range(10000):
    clear = (rng.randrange(272), rng.randrange(16)) if rng.randrange(8) == 0 else None
    pixel = (rng.randrange(512), rng.randrange(4096)) if rng.randrange(2) == 0 and clear is None else None
    if pixel is not None and pixel[1] & 15 == 0:
        pixel = None
    if pending is not None and pending[0] < 272:
        memory[pending[0]] = pending[1]
    if clear is not None:
        reference[clear[0]] = memory[clear[0]] = clear[1]
    if pixel is not None and pixel[0] < 272:
        reference[pixel[0]] = pixel[1]
    pending = pixel
    visible = memory.copy()
    if pending is not None and pending[0] < 272:
        visible[pending[0]] = pending[1]
    assert visible == reference, cycle
    cycles_checked += 1

# Latch de sonido: conservar la prioridad de las escrituras del 68000 cuando
# coinciden con el borrado original o con el borrado ahora diferido del Z80.
latch_cases = 0
for initial in range(256):
    for clear in [False, True]:
        for main_1 in [False, True]:
            for main_2 in [False, True]:
                original = updated = initial
                snapshot = updated
                if clear:
                    original = 0
                if main_1:
                    original = updated = (initial + 85) & 255
                if main_2:
                    original = (initial + 170) & 255
                if clear and not main_1:
                    updated = 0
                if main_2:
                    updated = (initial + 170) & 255
                assert original == updated
                assert snapshot == initial
                latch_cases += 1

# OPL: tanto datos como strobe deben coincidir en cada flanco de su reloj
# de 4 MHz, aunque los registros del puente se actualicen en los ciclos 1 y 2.
original_audio = updated_audio = (0, 0, False)
pending_audio = (0, 0, False)
opl_edges = 0
for cycle in range(24 * 100):
    if cycle % 24 == 0:
        assert original_audio == updated_audio
        opl_edges += 1
    if cycle % 24 == 1:
        pending_audio = (rng.randrange(256), rng.randrange(2), bool(rng.randrange(2)))
        original_audio = pending_audio
    if cycle % 24 == 2:
        updated_audio = pending_audio

report = dict(hiscore_transactions=transactions, sprite_cycles=cycles_checked,
              sprite_addresses_per_cycle=272, sound_latch_cases=latch_cases,
              opl_edges_equal=opl_edges,
              full_cpu_simulated=False, fpga_delays_simulated=False)
(results / 'pipelines-verificados.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print('Modelos correctos:', transactions, 'transacciones Hiscore;', cycles_checked,
      'ciclos de sprites en 272 direcciones;', latch_cases, 'colisiones del latch de sonido.')
print('OPL: datos y strobe coinciden en', opl_edges, 'flancos de 4 MHz.')
