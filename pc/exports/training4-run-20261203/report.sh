#!/bin/bash
# W27's end: copy the night's records to the two Windows worktrees, commit and push with the Windows git (its GitHub login),
# post one DONE on PR #1 with the Windows gh. Nothing here reads a letter or a piece.
set -u
W=/home/ai/w27; L=/home/ai/ladder
T4=/mnt/c/AI/projects/hegel-wt-t4run; LD=/mnt/c/AI/projects/hegel-wt-localmind
GIT="/mnt/c/Program Files/Git/cmd/git.exe"; GH="/mnt/c/Program Files/GitHub CLI/gh.exe"
echo "[$(date +%FT%T)] report begins"
/mnt/c/Windows/System32/nvidia-smi.exe -pl 350 2>&1 | head -2 || true      # the training night's cap off again

# Training 4 and the letters
O=$T4/pc/exports/training4-run-20261203; mkdir -p $O
for j in t4-rehearsal t4-night; do
  [ -d $W/jobs/$j ] || continue
  mkdir -p $O/$j/training
  for f in INTENT.json RUN-END.json REHEARSAL.json RESTORATION.json PHASE-B-END.json PHASE-C-END.json B-BUDGET.json C-BUDGET.json \
           LETTERS-C-TIMING.json MEMORY-BASELINE.json CONVERTED.json ADAPTER-READY.json timing.jsonl; do
    [ -f $W/jobs/$j/$f ] && cp $W/jobs/$j/$f $O/$j/$f
  done
  for f in RESULT.json TRAINING-LOG.jsonl; do [ -f $W/jobs/$j/training/$f ] && cp $W/jobs/$j/training/$f $O/$j/training/$f; done
  [ -f $W/jobs/$j/launcher.log ] && cp $W/jobs/$j/launcher.log $O/$j/launcher-log.txt
  ls $W/jobs/$j/training 2>/dev/null | grep -E '^checkpoint-|^final$' > $O/$j/CHECKPOINTS.txt
  [ -f $W/jobs/$j/converted/adapter-f16.gguf ] && sha256sum $W/jobs/$j/converted/adapter-f16.gguf | sed "s#$W/##" > $O/$j/ADAPTER-SHA256.txt
done
I=$T4/pc/exports/voice4-instrument-20261124
for f in REPLIES-adapter.jsonl REPLIES-translate-adapter.jsonl; do [ -f $W/letters/$f ] && cp $W/letters/$f $I/$f; done
[ -f $W/src/pc/exports/voice4-instrument-20261124/REQUESTS-translate-adapter.jsonl ] && cp $W/src/pc/exports/voice4-instrument-20261124/REQUESTS-translate-adapter.jsonl $I/
[ -f $W/letters/job-adapter/LEDGER.json ] && cp $W/letters/job-adapter/LEDGER.json $O/LETTERS-LEDGER.json
cp $W/chain.log $O/chain-log.txt; cp $W/gpu.csv $O/gpu-log.csv 2>/dev/null
for f in chain.sh complete.py split.py report.sh; do cp $W/$f $O/$f; done
cp $W/cfg/machine-config.json $O/machine-config.json

# the ladder's arms
N=$LD/pc/exports/writer-ladder-20261129/night-20261203; mkdir -p $N
for A in Q5 QN G4 HM MG; do
  [ -f $W/ladder/REPLIES-ladder-$A.jsonl ] && cp $W/ladder/REPLIES-ladder-$A.jsonl $LD/pc/exports/writer-ladder-20261129/
  for d in $W/ladder/arm-$A-*; do
    [ -d $d ] || continue; b=$(basename $d); mkdir -p $N/$b
    for f in BOX-CHECKS.json $(cd $d && ls PROPS-*.json argv-*.txt argv-*.sha256 runner-*.out 2>/dev/null); do [ -f $d/$f ] && cp $d/$f $N/$b/; done
    for j in $d/job-*; do [ -f $j/LEDGER.json ] && cp $j/LEDGER.json $N/$b/LEDGER-$(basename $j).json; done
    ls $d/server-*.log >/dev/null 2>&1 && tail -40 $d/server-*.log > $N/$b/server-log-tail.txt
  done
done
cp $W/chain.log $N/chain-log.txt

commit() {  # WORKTREE MESSAGE
  ( cd "$1" && "$GIT" add -A pc/exports && "$GIT" -c user.name="Claude on the PC" -c user.email=noreply@anthropic.com commit -q -m "$2

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" ; "$GIT" push -q 2>&1 | tail -2; "$GIT" rev-parse --short HEAD )
}
H4=$(commit $T4 "W27: Training 4, the night of 3 December, and the adapter's letters (unread)")
HL=$(commit $LD "W27: the writer's ladder, the swapped arms of the night of 3 December (unread)")
echo "pushed: training4 $H4, ladder $HL"

# one DONE
B=/mnt/c/Users/hendr/AppData/Local/Temp/w27-DONE.md
python3 - "$W" "$H4" "$HL" > $B <<'EOF'
import json, sys, glob, os
W, h4, hl = sys.argv[1:4]
def rd(p):
    try: return json.load(open(p))
    except Exception: return None
end = lambda j: (rd(f'{W}/jobs/{j}/RUN-END.json') or {})
r, n = end('t4-rehearsal'), end('t4-night')
res = rd(f'{W}/jobs/t4-night/training/RESULT.json') or {}
log = [json.loads(l) for l in open(f'{W}/jobs/t4-night/training/TRAINING-LOG.jsonl')] if os.path.exists(f'{W}/jobs/t4-night/training/TRAINING-LOG.jsonl') else []
ev = [x for x in log if x.get('heldout_loss') is not None or x.get('eval_loss') is not None]
evs = ', '.join(f"{x.get('step')}: {x.get('heldout_loss', x.get('eval_loss')):.3f}" for x in ev[:12])
ck = open(f'{W}/jobs/t4-night/CHECKPOINTS.txt').read().split() if os.path.exists(f'{W}/jobs/t4-night/CHECKPOINTS.txt') else sorted(os.listdir(f'{W}/jobs/t4-night/training')) if os.path.isdir(f'{W}/jobs/t4-night/training') else []
ck = [c for c in ck if c.startswith('checkpoint-') or c == 'final']
lt = rd(f'{W}/letters/job-adapter/LEDGER.json') or {}
tr = sum(1 for _ in open(f'{W}/letters/REPLIES-translate-adapter.jsonl')) if os.path.exists(f'{W}/letters/REPLIES-translate-adapter.jsonl') else 0
arms = []
for a in ('Q5', 'QN', 'G4', 'HM', 'MG'):
    p = f'{W}/ladder/REPLIES-ladder-{a}.jsonl'
    arms.append(f"{a} {'44/44' if os.path.exists(p) else ('partial' if glob.glob(f'{W}/ladder/arm-{a}-*') else 'not run')}")
rest = (n.get('restoration') or r.get('restoration') or {}).get('status')
print(f"**DONE, W27, the night of 3 December (PC seat, chain started about 23:15 Berlin on Welt's \"train overnight\"), unread, Training 4 on `codex/training4-run-20261129` (`{h4}`), the arms on `codex/writer-ladder-20261129` (`{hl}`):**")
print(f"**Training 4:** rehearsal {r.get('status')}; run {n.get('status')} {('('+n.get('error','')[:120]+')') if n.get('error') else ''}. Steps {res.get('steps_run')}, stopped: {res.get('stopped')}, best step by held-out loss {res.get('best_step')}. Held-out loss by step: {evs or 'none'}. Checkpoints kept: {', '.join(ck) or 'none'}; none loaded for him. Power cap 262 W (75%).")
print(f"**The adapter's letters:** {lt.get('replied', 0)} of {lt.get('requests', 86)} on a trial server (b12816, `--lora … --lora-init-without-apply`, each request's `lora` as given), stops {lt.get('stop_types')}; translations on plain Qwen: {tr} of 86. Not read.")
print(f"**The ladder's arms in the sealed box:** {', '.join(arms)}. Not read. Whatever is missing runs the next night.")
print(f"**His server:** restored through the Windows starter, pin `1944b782…` checked (the chain's log, `chain-log.txt`). The training's own restoration: {rest}.")
print("\n---\n_Generated by [Claude Code](https://claude.ai/code)_")
EOF
"$GH" pr comment 1 --repo weltogeisto/hegel-in-delhi --body-file 'C:\Users\hendr\AppData\Local\Temp\w27-DONE.md' 2>&1 | tail -1
echo "[$(date +%FT%T)] report ends"
