"""Rechaza auditorías con destinos negativos o truncadas por el límite."""
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
for kind in ['setup', 'hold']:
    if data[kind]['destinations'] != 0 or data[kind]['limit_reached']:
        raise SystemExit('La auditoría contiene destinos negativos o está truncada: ' + kind)
