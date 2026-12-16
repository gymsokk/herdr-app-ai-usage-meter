"""Offline smoke test. No real sessions, credentials or services."""
import datetime
import io
import json
import pathlib
import runpy
import tempfile
from contextlib import redirect_stdout
from unittest.mock import patch

with tempfile.TemporaryDirectory() as tmp:
    home = pathlib.Path(tmp)
    sessions = home / '.pi/agent/sessions/sample'
    sessions.mkdir(parents=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    entries = []
    for i, (provider, age) in enumerate([('strata', 2), ('ollama', 2), ('freeflow', 0)]):
        entries.append(json.dumps({
            'id': str(i), 'timestamp': (now - datetime.timedelta(days=age)).isoformat(),
            'message': {'role': 'assistant', 'provider': provider, 'model': 'example',
                        'content': 'PRIVATE_FIXTURE', 'usage': {'input': 12, 'output': 4}}
        }))
    (sessions/'sample.jsonl').write_text('\n'.join(entries + entries + ['{']))
    output = io.StringIO()
    with patch.object(pathlib.Path, 'home', return_value=home), \
         patch('urllib.request.urlopen', side_effect=OSError), redirect_stdout(output):
        runpy.run_path(str(pathlib.Path(__file__).parent/'usage-meters/count.py'))
    assert 'PRIVATE_FIXTURE' not in output.getvalue()
    rows = json.loads(output.getvalue())
    assert rows['Strata']['tokens'] == 16
    assert rows['Freeflow']['calls'] == 1
    assert rows['Ollama']['calls'] == rows['NVIDIA']['calls'] == 0
print('Offline counter checks passed')
