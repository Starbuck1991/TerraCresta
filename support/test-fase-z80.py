"""Modelo de los contadores RTL y sus enables; no simula la CPU completa."""
import json
import re
import sys
import random
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

root = Path(__file__).resolve().parents[1]
results = root / '.validation'
results.mkdir(exist_ok=True)
rtl = (root / 'terracresta.sv').read_text(encoding='utf-8')
sdc = (root / 'terracresta.sdc').read_text(encoding='utf-8')
periods = {}
for name in ['clk8_count', 'clk4_count']:
    assert re.search(r'reg \[5:0\] ' + name + r' = 0;', rtl)
    periods[name] = int(re.search(r'if \( ' + name + r' == (\d+) \)', rtl)[1]) + 1
assert periods['clk4_count'] == 2 * periods['clk8_count']
assert 'reg z80_read_sample = 0;' in rtl
assert 'z80_read_sample <= clk_4M;' in rtl
assert 'if (z80_read_sample && !z80_rd_n)' in rtl
assert re.search(r'if \(clk_4M\) begin\s*z80_latch_sample <= sound_latch;', rtl)
assert 'z80_din <= z80_latch_sample;' in rtl
counter8 = counter4 = pulse8 = pulse4 = sample_read = 0
cpu_edges, input_updates, original_updates = [], [], []
for cycle in range(24 * 100):
    # El bloque de z80_din observa el valor anterior del enable registrado.
    if pulse4:
        original_updates.append(cycle)
    if sample_read:
        input_updates.append(cycle)
    next8 = int(counter8 == 0)
    next4 = int(counter4 == 0)
    if next8 and not pulse8:
        cpu_edges.append(cycle)
    sample_read = pulse4
    pulse8, pulse4 = next8, next4
    counter8 = (counter8 + 1) % periods['clk8_count']
    counter4 = (counter4 + 1) % periods['clk4_count']
setup_distance = min(next(c for c in cpu_edges if c > update) - update
                     for update in input_updates[:-1])
return_distance = min(next(t for t in input_updates if t > edge) - edge
                      for edge in cpu_edges[:-2])
assert setup_distance == 10
assert return_distance == 2
assert all(new == old + 1 for old, new in zip(original_updates, input_updates))
# Las dos capturas quedan entre las mismas subidas consecutivas del Z80.
for old, new in zip(original_updates[:-1], input_updates[:-1]):
    assert next(c for c in cpu_edges if c > old) == next(c for c in cpu_edges if c > new)
assert re.search(r'set_multicycle_path -setup -start ' + str(setup_distance), sdc)
assert re.search(r'set_multicycle_path -hold -start ' + str(setup_distance - 1), sdc)
assert re.search(r'set_multicycle_path -setup -end ' + str(return_distance), sdc)
assert re.search(r'set_multicycle_path -hold -end ' + str(return_distance - 1), sdc)

# ROM, RAM y controles cambian en clk_8M; el latch del 68000 puede cambiar
# entre las dos capturas. Comparar lo que observa la CPU, sin simular T80.
rng = random.Random(20261203)
old_din = new_din = latch = snapshot = 0
rom = ram = 0
rd = False
select = 0
read_sources = set()
cpu_observations = 0
old_events = set(original_updates)
new_events = set(input_updates)
cpu_events = set(cpu_edges)
for cycle in range(24 * 100):
    if cycle in cpu_events:
        assert old_din == new_din, (cycle, old_din, new_din)
        cpu_observations += 1
        rd = bool(rng.randrange(2))
        select = rng.randrange(5)  # ROM, RAM, borrar latch, leer latch, sin dispositivo.
        rom, ram = rng.randrange(256), rng.randrange(256)
    if cycle in old_events:
        if rd:
            old_din = [rom, ram, 0, latch, 0][select]
            read_sources.add(select)
        snapshot = latch
    if cycle in new_events and rd:
        new_din = [rom, ram, 0, snapshot, 0][select]
    if cycle in old_events and rd and select == 2:
        latch = 0
    if cycle % 6 == 1 and rng.randrange(2):
        latch = rng.randrange(256)
assert read_sources == set(range(5))
report = dict(periods=periods, cpu_edges=cpu_edges[:6], input_updates=input_updates[:3],
              setup_cycles=setup_distance, return_cycles=return_distance,
              original_updates=original_updates[:3],
              cpu_observations_equal=cpu_observations,
              read_sources_covered=len(read_sources), full_cpu_simulated=False)
(results / 'fase-z80-verificada.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print('Modelo RTL: dato→CPU = 10 ciclos; CPU→dato = 2 ciclos. Captura retrasada un ciclo dentro de la misma fase del Z80.')
print('Modelo de bus: cinco fuentes de lectura y', cpu_observations, 'observaciones de CPU coinciden, incluido el latch de sonido.')
