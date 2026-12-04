"""Split a requests file into N part files (whole requests, round robin), or join the parts' replies back in the file's order.
    python3 split.py split REQUESTS N OUTDIR STEM      -> OUTDIR/REQUESTS-STEM-1.jsonl ... -N.jsonl
    python3 split.py join REQUESTS OUT PART_REPLIES...  -> OUT only if every id has a reply"""
import json, sys
from pathlib import Path

if sys.argv[1] == 'split':
    req, n, outdir, stem = sys.argv[2], int(sys.argv[3]), Path(sys.argv[4]), sys.argv[5]
    lines = [l for l in open(req, encoding='utf-8').read().splitlines() if l.strip()]
    for k in range(n):
        (outdir / f'REQUESTS-{stem}-{k + 1}.jsonl').write_text(''.join(l + '\n' for l in lines[k::n]), encoding='utf-8')
    print(len(lines), 'requests in', n, 'parts')
else:
    req, out, parts = sys.argv[2], Path(sys.argv[3]), sys.argv[4:]
    ids = [json.loads(l)['id'] for l in open(req, encoding='utf-8') if l.strip()]
    got = {}
    for p in parts:
        if Path(p).exists():
            for l in open(p, encoding='utf-8'):
                if l.strip():
                    d = json.loads(l)
                    got[d['id']] = d
    missing = [i for i in ids if i not in got]
    if missing:
        print('incomplete:', len(ids) - len(missing), 'of', len(ids))
        sys.exit(1)
    out.write_text(''.join(json.dumps(got[i], ensure_ascii=False) + '\n' for i in ids), encoding='utf-8')
    print('joined', len(ids))
