#!/bin/bash
# W41 step 1 (pc/DREAM-3.md, "For the PC seat"): a clean checkout of main at 9b23859c, the rows built once more into a scratch folder
# outside it, every sha256 compared. No GPU. Run as root. Log /home/ai/w41/check.log; result /home/ai/w41/CHECK.json
set -u
W=/home/ai/w41; RS=$W/run-src; SCR=$W/scratch; LOG=$W/check.log
D1=pc/exports/haeresiarch-dream-1; D3=pc/exports/haeresiarch-dream-3
export TZ=Europe/Berlin
mkdir -p $W && chown ai:ai $W
log() { echo "[$(date +%FT%T)] $*" >> $LOG; }
asai() { su ai -s /bin/bash -c "$1"; }
rm -rf $RS $SCR
asai "git clone -q https://github.com/weltogeisto/hegel-in-delhi.git $RS && cd $RS && git checkout -q --detach 9b23859c" >> $LOG 2>&1
log "checkout $(cd $RS && git rev-parse HEAD), clean: $(cd $RS && git status --porcelain | wc -l) changed"
asai "cd $RS && python3 -m haeresiarch.dream build --binding hegel_delhi --attempt $D1/ATTEMPT.json --trunk $D1/room/lives/t7101 --sibling $D1/room/lives/d7102 --from 1 --to 30 --recent 7 --out $SCR" > $W/build.out 2>&1; rc=$?
log "build exit $rc: $(tail -3 $W/build.out | tr '\n' ' ' | cut -c1-300)"
log "checkout after the build: $(cd $RS && git status --porcelain | wc -l) changed"
python3 - $RS/$D3/build $SCR $RS/$D1/build $rc > $W/CHECK.json <<'EOF'
import hashlib, json, sys
from pathlib import Path
d3, scr, d1, rc = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
files = lambda d: sorted(str(p.relative_to(d)) for p in d.rglob('*') if p.is_file()) if d.exists() else []
fs, f3 = files(scr), files(d3)
diff = [f for f in fs if f not in f3 or h(scr/f) != h(d3/f)]
only_d3 = [f for f in f3 if f not in fs]
train = d3/'TRAIN.jsonl'
out = dict(build_exit=rc, scratch_files=len(fs), d3_files=len(f3), differ=diff, only_in_d3=only_d3,
           train_rows=sum(1 for l in train.read_text(encoding='utf-8').splitlines() if l.strip()) if train.exists() else None,
           train_sha256=h(train) if train.exists() else None,
           train_sha_declared=(h(train) if train.exists() else '') == '3177e1374f17adf93e884bf20156be18f32acbdae4cea4e10a962584f17c4a1f',
           heldout_as_d1=(d3/'HELDOUT.jsonl').exists() and h(d3/'HELDOUT.jsonl') == h(d1/'HELDOUT.jsonl'),
           recollect_as_d1=(d3/'REQUESTS-recollect.jsonl').exists() and h(d3/'REQUESTS-recollect.jsonl') == h(d1/'REQUESTS-recollect.jsonl'),
           shas={f: h(scr/f)[:16] for f in fs})
out['GO'] = rc == 0 and len(fs) > 0 and not diff and not only_d3 and out['train_rows'] == 104 and out['train_sha_declared'] and out['heldout_as_d1'] and out['recollect_as_d1']
print(json.dumps(out, indent=1))
EOF
log "check: $(python3 -c "import json;d=json.load(open('$W/CHECK.json'));print('GO' if d['GO'] else 'BLOCKED', d['scratch_files'], 'files')")"
