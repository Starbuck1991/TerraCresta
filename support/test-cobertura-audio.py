"""Ejecuta la comprobación Tcl real con el inventario post-fit y casos incompletos."""
import re
import sys
import tkinter
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
root = Path(__file__).resolve().parents[1]
lines = (root / 'support/fixtures/audio-regs-postfit.txt').read_text(encoding='utf-8').split('NOMBRES AMPLIADOS')[0].splitlines()
names = [line for line in lines if line.startswith('emu:') and re.search(r'\|(?:dac1\[|dac2\[|sound_data\[|sound_addr$|sound_wr$|sound_latch\[)', line)]
names = list(dict.fromkeys(names))
assert len(names) == 44
sdc = (root / 'terracresta.sdc').read_text(encoding='utf-8')
start = sdc.index('foreach {tc_audio_name tc_audio_width}')
body = sdc[start:sdc.index('set_multicycle_path', start)]
tcl = tkinter.Tcl()
tcl.eval('proc get_node_info {args} {return [lindex $args end]}')
tcl.eval('proc foreach_in_collection {name collection body} {upvar 1 $name node; foreach node $collection {uplevel 1 $body}}')

def validate(collection):
    tcl.setvar('tc_z80_audio', tcl.call('list', *collection))
    tcl.eval(body)

validate(names)
logical = sorted({re.sub(r'(?:_OTERM\d+|~DUPLICATE)$', '', name) for name in names})
assert len(logical) == 34
validate(logical)
for name in logical:
    # Quitar todas las réplicas de un bit debe producir un error específico.
    incomplete = [node for node in names if re.sub(r'(?:_OTERM\d+|~DUPLICATE)$', '', node) != name]
    try:
        validate(incomplete)
    except tkinter.TclError as exc:
        assert 'falta cobertura' in str(exc)
    else:
        raise AssertionError('No se detectó la ausencia: ' + name)
print('Cobertura Tcl: acepta 34 bits lógicos y 44 registros físicos; detecta los 34 casos de bit ausente.')
