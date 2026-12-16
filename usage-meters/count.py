"""Read only Pi usage metadata on this host. Print aggregates, never session text."""
import datetime, json, pathlib, re, time, urllib.request

root = pathlib.Path.home() / '.pi/agent'
now = time.time()
day = 86400
rows = {k: dict(calls=0, tokens=0, limited=0) for k in ('Freeflow', 'NVIDIA', 'Ollama', 'Strata')}
try:
    providers = json.loads((root/'models.json').read_text())['providers']
except (OSError, ValueError, KeyError):
    providers = {}
seen = set()
for f in (root/'sessions').glob('*/*.jsonl'):
    try:
        if f.stat().st_mtime < now - 7*day:
            continue
        with f.open('rb') as stream:
            for line in stream:
                if b'"assistant"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                    m = entry.get('message') or {}
                    if m.get('role') != 'assistant':
                        continue
                    provider = m['provider'].lower()
                    model = m['model']
                    config = providers.get(provider, {})
                    name = next((k for k in rows if k.lower() in provider), None)
                    if not name and 'nvidia.com' in config.get('baseUrl', ''):
                        name = 'NVIDIA'
                    if not name:
                        continue
                    stamp = datetime.datetime.fromisoformat(entry['timestamp'].replace('Z', '+00:00')).timestamp()
                    if stamp < now - (7 if name == 'Strata' else 1)*day:
                        continue
                    key = (stamp, entry.get('id'), model)
                    if key in seen:
                        continue
                    seen.add(key)
                    row = rows[name]
                    if m.get('stopReason') in ('error', 'aborted'):
                        if re.search(r'\b429\b|rate.limit|quota', str(m.get('errorMessage')), re.I):
                            row['limited'] += 1
                        continue
                    usage = m.get('usage') or {}
                    total = int(usage.get('totalTokens') or sum(usage.get(k, 0) for k in ('input','output','cacheRead','cacheWrite')))
                    row['calls'] += 1
                    row['tokens'] += total
                    if name == 'Strata' and stamp > row.get('last', 0):
                        cap = next((x.get('contextWindow') for x in config.get('models', []) if x['id'] == model), None)
                        row.update(last=stamp, model=model, context=total, cap=cap)
                except (KeyError, ValueError, AttributeError, TypeError):
                    continue
    except OSError:
        continue
try:
    with urllib.request.urlopen('http://127.0.0.1:11434/api/ps', timeout=1) as response:
        rows['Ollama']['loaded'] = len(json.load(response)['models'])
except Exception:
    pass
try:
    url = providers['strata']['baseUrl'].rstrip('/')
    if url.startswith(('http://127.0.0.1:', 'http://localhost:')):
        with urllib.request.urlopen(url + '/models', timeout=2) as response:
            rows['Strata']['online'] = bool(json.load(response)['data'])
except Exception:
    pass
try:
    with (root/'pi-freeflow.log').open('rb') as f:
        f.seek(max(0, f.seek(0, 2)-2000000))
        for line in f:
            if b'"status":429' not in line:
                continue
            match = re.search(rb'"model":"([a-zA-Z0-9_./:-]+)"', line)
            if match and datetime.datetime.fromisoformat(line[1:24].decode()+'+00:00').timestamp() > now-day:
                rows['Freeflow']['rejected'] = match[1].decode()
except (OSError, ValueError):
    pass
print(json.dumps(rows))
