"""W27: send a requests file of plain /completion calls (pc/exports/voice4-instrument-20261124/REQUESTS-adapter.jsonl) to a trial server.
Each request's params go as given, its `lora` field exactly as given. A call whose begin is recorded and whose end is not is never sent again.
    python3 complete.py REQUESTS PORT JOB OUT [WORKERS]
OUT gets {"id", "reply"} lines in the file's order when every call has answered; JOB/LEDGER.json the counts. Replies are not read here."""
import hashlib, json, sys, threading, time, urllib.request
from pathlib import Path

req, port, job, out = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
workers = int(sys.argv[5]) if len(sys.argv) > 5 else 3
rows = [json.loads(l) for l in open(req, encoding='utf-8') if l.strip()]
job.mkdir(parents=True, exist_ok=True)
rec = job / 'receipts'
rec.mkdir(exist_ok=True)
stem = lambda rid: rec / hashlib.sha256(rid.encode()).hexdigest()[:24]
lock, queue, failed = threading.Lock(), [r for r in rows], []


def call(r):
    s = stem(r['id'])
    done, begin = Path(str(s) + '.done.json'), Path(str(s) + '.begin.json')
    if done.exists():
        return
    if begin.exists():
        failed.append({'id': r['id'], 'error': 'begun before and never ended: not sent again'})
        return
    body = dict(prompt=r['prompt'], stream=False, **r['params'])
    begin.write_text(json.dumps({'id': r['id'], 'utc': time.time()}))
    try:
        q = urllib.request.Request(f'http://127.0.0.1:{port}/completion', data=json.dumps(body).encode(),
                                   headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(q, timeout=900) as resp:
            raw = resp.read()
        d = json.loads(raw)
        if not isinstance(d.get('content'), str):
            raise RuntimeError('no content')
        done.write_text(json.dumps({'id': r['id'], 'reply': d['content'], 'stop_type': d.get('stop_type'),
                                    'tokens_predicted': d.get('tokens_predicted'), 'utc': time.time()}, ensure_ascii=False))
    except Exception as e:
        failed.append({'id': r['id'], 'error': type(e).__name__ + ': ' + str(e)[:200]})


def worker():
    while True:
        with lock:
            if not queue:
                return
            r = queue.pop(0)
        call(r)


ts = [threading.Thread(target=worker) for _ in range(workers)]
[t.start() for t in ts]
[t.join() for t in ts]
replies = {}
for r in rows:
    d = Path(str(stem(r['id'])) + '.done.json')
    if d.exists():
        replies[r['id']] = json.loads(d.read_text())
complete = len(replies) == len(rows)
if complete:
    out.write_text(''.join(json.dumps({'id': r['id'], 'reply': replies[r['id']]['reply']}, ensure_ascii=False) + '\n' for r in rows),
                   encoding='utf-8')
stops = {}
for v in replies.values():
    stops[v.get('stop_type')] = stops.get(v.get('stop_type'), 0) + 1
ledger = {'requests': len(rows), 'replied': len(replies), 'failed': failed, 'complete': complete, 'stop_types': stops,
          'requests_sha256': hashlib.sha256(Path(req).read_bytes()).hexdigest(),
          'replies_sha256': hashlib.sha256(out.read_bytes()).hexdigest() if complete else None, 'training_eligible': False}
(job / 'LEDGER.json').write_text(json.dumps(ledger, indent=1))
print(json.dumps({k: ledger[k] for k in ('requests', 'replied', 'complete', 'stop_types')}), len(failed), 'failed')
sys.exit(0 if complete else 1)
