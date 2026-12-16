"""Fetch read-only account totals and merge Pi counters from both machines."""
import concurrent.futures, json, pathlib, shutil, subprocess, sys, urllib.request

home = pathlib.Path.home()
source = pathlib.Path(__file__).with_name('count.py').read_text()

def read(path):
    try:
        return json.loads((home/path).read_text())
    except (OSError, ValueError):
        return {}

def fetch(url, token, **headers):
    if not token:
        return None
    headers['Authorization'] = 'Bearer ' + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=6) as r:
        return json.load(r)

def openai():
    account = read('.codex/auth.json')['tokens']
    data = fetch('https://chatgpt.com/backend-api/wham/usage', account['access_token'],
                 **{'ChatGPT-Account-Id':account['account_id']})
    limits = data['rate_limit']
    return {str(w['limit_window_seconds']): [w['used_percent'], w['reset_at']]
            for w in (limits.get('primary_window'), limits.get('secondary_window')) if w}

def router(path):
    key = read('.pi/agent/auth.json')['openrouter']['key']
    d = fetch('https://openrouter.ai/api/v1/'+path, key)['data']
    if path == 'credits':
        return round(d['total_credits']-d['total_usage'], 4)
    free = d['free_model_daily_requests']
    return [free['remaining'], free['limit']]

settings = read('.config/herdr-app-ai-usage-meter/settings.json')
machine = settings.get('remote') if isinstance(settings, dict) else None

def count(remote=False):
    cmd = [sys.executable, '-I', '-']
    if remote:
        hc = shutil.which('hc') or str(home/'.local/bin/hc')
        cmd = [hc, 'exec', '--on', machine, '-i', 'python3 -I -']
    return json.loads(subprocess.check_output(cmd, input=source.encode(), timeout=9, stderr=subprocess.DEVNULL))

def plan():
    with urllib.request.urlopen('http://127.0.0.1:11434/api/me', data=b'{}', timeout=3) as r:
        return json.load(r)['plan']

def safe(fn):
    try:
        return fn()
    except Exception:
        return None

jobs = dict(openai=openai, credits=lambda:router('credits'), free=lambda:router('key'),
            plan=plan, local=count)
if machine:
    jobs['remote'] = lambda: count(True)
with concurrent.futures.ThreadPoolExecutor(len(jobs)) as pool:
    report = dict(zip(jobs, pool.map(safe, jobs.values())))
    report['remoteEnabled'] = bool(machine)
    print(json.dumps(report))
