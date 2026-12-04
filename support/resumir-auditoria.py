"""Resume destinos negativos por función; no oculta ni altera restricciones."""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
folder = Path(sys.argv[1])
reports = {}
for kind in ['setup', 'hold']:
    path = folder / ('destinos-' + kind + '-negativos.txt')
    rows = []
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        if line.startswith('Path #1:'):
            break
        if line.startswith('; -'):
            cells = [cell.strip() for cell in line.split(';')[1:-1]]
            rows.append((float(cells[0]), cells[1], cells[2]))
    groups = defaultdict(list)
    for slack, source, target in rows:
        if '|jtframe_hiscore:' in target or '|hs_rdata[' in target:
            group = 'Hiscore'
        elif '|sprite_' in target:
            group = 'Sprites'
        elif any('|' + name in target for name in ['dac1', 'dac2', 'sound_', 'z80_']):
            group = 'Audio Z80'
        else:
            group = target
        groups[group].append(slack)
    result = {name: dict(destinations=len(values), worst_slack_ns=min(values)) for name, values in groups.items()}
    reports[kind] = dict(destinations=len(rows), limit_reached=len(rows) == 1000, groups=result)
    print(kind + ':', len(rows), 'destinos con margen negativo.')
    for name, entry in result.items():
        print('  ' + name + ':', entry['destinations'], 'destinos; peor margen', entry['worst_slack_ns'], 'ns')
(folder / 'resumen.json').write_text(json.dumps(reports, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
