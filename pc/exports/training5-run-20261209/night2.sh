#!/bin/bash
# W45b, 9 December night: Training 5's second run and the asking (cloud's order by message; DECISIONS 91, 92).
# Same checkout of main c2da5793 (/home/ai/w45/src), recipe essays, cap 262 W. Job t5-run2 (t5-run untouched).
# A cause outside the training (power state, server, clock) may be retried once the same night as t5-run2b.
# Run as root. Log /home/ai/w45/night2.log
set -u
W=/home/ai/w45; RS=$W/src; LOG=$W/night2.log; JOBS=$W/jobs
T5=pc/exports/training5-20261202
WT=/mnt/c/AI/projects/hegel-wt-t5run
NB=b12816; R=/home/ai/local-ai/llama/release-$NB
NEWBIN=$R/llama-$NB/llama-server; NEWCUDA=$R/cudart-llama-$NB-bin-ubuntu-cuda-12.8-x64/cudart-llama-$NB-bin-ubuntu-cuda-12.8-x64
BASE=/mnt/c/AI/models/Qwen3.8-27B/Qwen3.8-27B-UD-Q4_K_M.gguf
LIVEBIN=/home/ai/local-ai/llama/release-b11429/llama-b11429/llama-server
PIN=1944b782a1c3557851d1c3639e04e43072e6c2a6e8eff6e96978f96d6e48d6b0
GIT="/mnt/c/Program Files/Git/cmd/git.exe"; GH="/mnt/c/Program Files/GitHub CLI/gh.exe"
export TZ=Europe/Berlin
log() { echo "[$(date +%FT%T)] $*" >> $LOG; }
asai() { su ai -s /bin/bash -c "$1"; }
health() { curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:$1/health; }
gpu_used() { nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -dc 0-9; }
argvcheck() {
  python3 - "$PIN" <<'EOF'
import hashlib, os, sys
from pathlib import Path
found = []
for p in Path('/proc').iterdir():
    try:
        if p.name.isdigit() and (p/'comm').read_text().strip() == 'llama-server':
            raw = (p/'cmdline').read_bytes()
            if b'--port\x008082\x00' in raw:
                found.append((hashlib.sha256(raw).hexdigest(), os.readlink(p/'cwd')))
    except OSError:
        pass
sys.exit(0 if found == [(sys.argv[1], '/home/ai/hegel-in-delhi')] else 1)
EOF
}
live_up() { [ "$(health 8082)" = 200 ] && argvcheck; }
start_live() {
  if live_up; then return 0; fi
  log "starting his server through the Windows starter"
  /mnt/c/Windows/System32/schtasks.exe /Run /TN "Hegel Qwen 8082 GPU" >> $LOG 2>&1
  for i in $(seq 1 80); do sleep 3; live_up && { log "his server answers, pin matches, gpu $(gpu_used) MiB"; return 0; }; done
  log "HIS SERVER DID NOT COME BACK"; return 1
}
stop_live() {
  local clear=0 busy
  while [ $clear -lt 3 ]; do
    busy=$(curl -s -m 5 http://127.0.0.1:8082/slots | python3 -c 'import sys,json;print(any(s.get("is_processing") for s in json.load(sys.stdin)))' 2>/dev/null)
    if [ "$busy" = "False" ]; then clear=$((clear+1)); else clear=0; fi
    sleep 10
  done
  argvcheck || { log "8082 is not the pinned live server: untouched"; return 1; }
  for s in $(asai 'tmux ls -F "#{session_name}" 2>/dev/null' | grep '^hegel-server-'); do asai "tmux kill-session -t $s"; done
  for i in $(seq 1 30); do pgrep -f "^$LIVEBIN" >/dev/null || break; sleep 1; done
  pgrep -f "^$LIVEBIN" >/dev/null && { log "live server would not stop"; return 1; }
  sleep 3; log "his server stopped; gpu $(gpu_used) MiB"; return 0
}
post() {
  local f=/mnt/c/Users/hendr/AppData/Local/Temp/w45b-post-$(date +%H%M%S).md
  { cat; echo; echo "---"; echo "🤖 Generated with [Claude Code](https://claude.com/claude-code)"; } > $f
  "$GH" pr comment 1 --repo weltogeisto/hegel-in-delhi --body-file "$(echo $f | sed 's#^/mnt/c#C:#; s#/#\\#g')" >> $LOG 2>&1
}
push() {  # WORKTREE BRANCH MESSAGE -> short hash
  ( cd $1 && "$GIT" fetch -q github && "$GIT" merge -q --ff-only github/$2 >/dev/null 2>&1; "$GIT" add -A pc/exports && "$GIT" -c user.name="Claude on the PC" -c user.email=noreply@anthropic.com commit -q -m "$3

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" >/dev/null 2>&1; "$GIT" push -q github HEAD:$2 >/dev/null 2>&1; "$GIT" rev-parse --short HEAD | tr -d '\r' )
}
cap() { /mnt/c/Windows/System32/nvidia-smi.exe -pl $1 >> $LOG 2>&1; }
finish() {
  asai "tmux kill-session -t t5-trial2" 2>/dev/null
  start_live || start_live
  cap 350
  log "the end; his server: $(live_up && echo 'answers, pin matches' || echo 'NOT UP')"
}

# --- the lock (atomic); another worker holding it means: do nothing
mkdir $W/t5-run2.lock 2>/dev/null || { echo "[$(date +%FT%T)] lock exists: another worker has the run; nothing done" >> $LOG; exit 0; }
echo "$$ $(date +%FT%T)" > $W/t5-run2.lock/owner
trap finish EXIT
log "W45b started (pid $$)"

# --- the checkout, unchanged
MAIN=$(cd $RS && git rev-parse --short HEAD); DIRTY=$(cd $RS && git status --porcelain | wc -l)
ok=1; [ "$MAIN" = c2da579 ] || [ "$(cd $RS && git rev-parse HEAD | cut -c1-8)" = c2da5793 ] || ok=0; [ "$DIRTY" = 0 ] || ok=0
for p in "$T5/TRAIN.jsonl:2414f51b" "$T5/HELDOUT.jsonl:7a9bd913" "$T5/REQUESTS-adapter-reformbill.jsonl:1adf7554"; do
  f=${p%%:*}; s=${p##*:}; h=$(sha256sum $RS/$f | cut -c1-8); log "$f $h"; [ "$h" = $s ] || ok=0
done
[ $ok = 1 ] || { printf '%s\n' "**BLOCKED, W45b (PC seat, $(date +%H:%M)):** the checkout is not clean main \`c2da5793\` or a file's sha256 differs (\`/home/ai/w45/night2.log\`). Nothing run." | post; exit 1; }
log "checkout $MAIN clean, hashes match"
mkdir -p $JOBS && chown ai:ai $JOBS

# --- restore-by: 07:15Z if VERIFIED, else the latest quarter hour that is
REC=""
receipt() {  # RESTORE_BY -> 0 if VERIFIED (REC set)
  local rec=$W/POWER-RECEIPT-W45b-$(date +%H%M%S)-$(echo $1 | tr -dc 0-9 | cut -c9-12).json
  asai "cd $RS && python3 -m pc.power_receipt --state /mnt/c/ProgramData/PCPowerGuard/state.json --out $rec --restore-by $1" >> $LOG 2>&1
  chown ai:ai $rec 2>/dev/null
  if python3 -c "import json,sys;sys.exit(0 if json.load(open('$rec'))['status']=='VERIFIED' else 1)" 2>/dev/null; then REC=$rec; return 0; fi
  return 1
}
pick() {  # -> RR, REC
  RR=NONE; local t=$(date -u -d '2026-12-10T07:15:00Z' +%s) now=$(date +%s)
  while [ $t -gt $(( now + 3*3600 )) ]; do
    local c=$(date -u -d @$t +%FT%T)Z
    if receipt $c; then RR=$c; log "receipt VERIFIED for $RR: $REC"; return 0; fi
    log "receipt not VERIFIED for $c"; t=$(( t - 900 ))
  done
  return 1
}
config() {  # OUT PI_RECEIPTS
  python3 - "$1" "$2" "$REC" <<EOF
import json, sys
out, pi, rec = sys.argv[1:4]
c = json.load(open('/home/ai/w27/cfg/machine-config.json'))
c.update(recipe_name='essays', train='$RS/$T5/TRAIN.jsonl', heldout='$RS/$T5/HELDOUT.jsonl', pi_receipts=pi, power_receipt=rec,
         passed_rehearsal='$JOBS/t5-rehearsal/REHEARSAL.json')
open(out, 'w').write(json.dumps(c, indent=1) + '\n')
EOF
  chown ai:ai $1
}
SHA=""
intent() {  # JOB CFG RR
  local out
  out=$(asai "cd $RS && python3 -m pc.run_training4 --write-intent $JOBS/$1 --restore-by $3 < $2" 2>>$LOG)
  log "intent $1 (restore by $3): $out"
  SHA=$(echo "$out" | python3 -c 'import sys,json;print(json.load(sys.stdin)["sha256"])' 2>/dev/null) || { SHA=""; return 1; }
  [ -n "$SHA" ]
}
launch() {
  asai "cd $RS && python3 -m pc.run_training4 --intent $JOBS/$1/INTENT.json --intent-sha256 $SHA" >> $LOG 2>&1
  log "$1 ended: $(endline $1)"
}
endline() { python3 -c "import json;d=json.load(open('$JOBS/$1/RUN-END.json'));print(d['status'], (d.get('error') or '')[:300], (d.get('restoration_error') or '')[:200])" 2>&1; }

run_once() {  # JOB PI_RECEIPTS -> TRAINED yes/no
  live_up || start_live
  pick || { printf '%s\n' "**BLOCKED, W45b (PC seat, $(date +%H:%M)):** no restore-by between now+3 h and 08:15 Berlin gives a VERIFIED power receipt (\`/home/ai/w45/night2.log\`). Nothing trained. His server: $(live_up && echo 'pinned, answers' || echo 'NOT UP')." | post; return 2; }
  config $W/cfg-$1.json $2
  live_up || start_live
  if ! intent $1 $W/cfg-$1.json $RR; then
    printf '%s\n' "**BLOCKED, W45b (PC seat, $(date +%H:%M)):** no intent could be written for \`$1\` with \`--restore-by $RR\` (\`/home/ai/w45/night2.log\`). Nothing trained. His server: $(live_up && echo 'pinned, answers' || echo 'NOT UP')." | post; return 2
  fi
  printf '%s\n' "**START, W45b (PC seat, $(date +%H:%M) Berlin, decision 91):** Training 5's second run \`$1\` (main \`c2da5793\`, recipe \`essays\`, cap 262 W, \`--restore-by $RR\`), intent \`${SHA:0:8}…\`." | post
  log "RUN STARTS $1 restore-by $RR"
  launch $1
  grep -q LETTERS_TRAINED_SMOKE_VERIFIED_EVALUATION_PENDING $JOBS/$1/RUN-END.json 2>/dev/null && return 0
  return 1
}

cap 262
JOB=t5-run2; run_once t5-run2 /home/faqts/hegel-eval/training5-20261209-run2; rc=$?
RETRIED=""
if [ $rc = 1 ]; then
  err=$(endline t5-run2)
  # a cause outside the training: power state, server, clock; retry once if it can still finish (>= 4 h before 07:15Z)
  if echo "$err" | grep -qiE 'power state|power_state|receipt|clock|server|8082|restore'; then
    left=$(( $(date -u -d '2026-12-10T07:15:00Z' +%s) - $(date +%s) ))
    if [ $left -ge 14400 ]; then
      log "outside cause ($err); retrying as t5-run2b"; RETRIED="t5-run2 failed outside the training ($err); "
      JOB=t5-run2b; run_once t5-run2b /home/faqts/hegel-eval/training5-20261209-run2b; rc=$?
    fi
  fi
fi
TRAINED=no; [ $rc = 0 ] && TRAINED=yes

# --- the asking on a trial server
ADAPTER=$JOBS/$JOB/converted/adapter-f16.gguf; AJ=$W/asking2; mkdir -p $AJ && chown ai:ai $AJ; ASK="not asked"
if [ $TRAINED = yes ]; then
  rrs=$(date -u -d "$RR" +%s)
  if [ -s $ADAPTER ] && [ $(( rrs - $(date +%s) )) -gt 1800 ] && stop_live; then
    asai "tmux new-session -d -s t5-trial2 -c /home/ai 'exec env LD_LIBRARY_PATH=$NEWCUDA $NEWBIN -m $BASE -ngl 99 -c 12288 -np 3 --host 127.0.0.1 --port 18803 --alias qwen --lora $ADAPTER --lora-init-without-apply >> $AJ/trial-server.log 2>&1'"
    for i in $(seq 1 80); do [ "$(health 18803)" = 200 ] && break; sleep 3; done
    if [ "$(health 18803)" = 200 ] && [ "$(gpu_used)" -ge 12000 ]; then
      log "trial server ready; adapters $(curl -s http://127.0.0.1:18803/lora-adapters | tr -d '\n' | cut -c1-200)"
      asai "timeout $(( rrs - $(date +%s) - 900 )) python3 /home/ai/w27/complete.py $RS/$T5/REQUESTS-adapter-reformbill.jsonl 18803 $AJ/job-adapter-reformbill $AJ/REPLIES-adapter-reformbill.jsonl 3" >> $LOG 2>&1
      ASK=$(python3 -c "import json;d=json.load(open('$AJ/job-adapter-reformbill/LEDGER.json'));print(d['replied'],'of',d['requests'],'stops',d.get('stop_types'))" 2>&1)
    else log "trial server not ready"; tail -5 $AJ/trial-server.log >> $LOG; ASK="the trial server did not come up"; fi
    asai "tmux kill-session -t t5-trial2" 2>/dev/null; sleep 5
  else ASK="not asked (no adapter, too little time, or his server could not be stopped cleanly)"; fi
fi
log "asking: $ASK"
start_live || start_live; cap 350
PIN_OK=$(live_up && echo yes || echo no); log "his server after: pin ok $PIN_OK"

# --- push and post
D=$WT/pc/exports/training5-run-20261209; mkdir -p $D
for j in t5-run2 t5-run2b; do
  [ -d $JOBS/$j ] || continue; mkdir -p $D/$j/training
  for f in INTENT.json RUN-BEGIN.json RUN-END.json RESTORATION.json PHASE-B-END.json PHASE-C-END.json CONVERTED.json B-BUDGET.json C-BUDGET.json LETTERS-C-TIMING.json timing.jsonl; do [ -f $JOBS/$j/$f ] && cp $JOBS/$j/$f $D/$j/; done
  for f in RESULT.json TRAINING-LOG.jsonl; do [ -f $JOBS/$j/training/$f ] && cp $JOBS/$j/training/$f $D/$j/training/; done
  [ -f $JOBS/$j/converted/adapter-f16.gguf ] && sha256sum $JOBS/$j/converted/adapter-f16.gguf | sed "s#$JOBS/##" > $D/$j/ADAPTER-SHA256.txt
done
[ -n "$REC" ] && cp $REC $D/ 2>/dev/null
[ -s $AJ/REPLIES-adapter-reformbill.jsonl ] && cp $AJ/REPLIES-adapter-reformbill.jsonl $WT/$T5/
[ -f $AJ/job-adapter-reformbill/LEDGER.json ] && cp $AJ/job-adapter-reformbill/LEDGER.json $WT/$T5/LEDGER-adapter-reformbill.json
cp $W/night2.sh $D/; cp $LOG $D/night2-log.txt
H=$(push $WT codex/training5-run-20261209 "W45b: Training 5's second run ($JOB, essays) and the asking (unread)")
[ $rc = 2 ] && { log "blocked; pushed $H"; exit 1; }
RJ=$JOBS/$JOB/training/RESULT.json
if [ -f $RJ ]; then
  res=$(python3 -c "import json;d=json.load(open('$RJ'));print('steps',d.get('steps_run'),', stopped:',d.get('stopped'),', best checkpoint by held-out loss: step',d.get('best_step'),'(held-out',round(d.get('best_heldout_loss') or 0,4),')')" 2>&1)
  excl=$(python3 -c "import json;d=json.load(open('$RJ'));e=d.get('examples_excluded') or {};print(len(e.get('train',[])),len(e.get('heldout',[])))" 2>&1)
  rows="train ${excl%% *} of 697, held-out ${excl##* } of 78 (\`$JOB/training/RESULT.json\`)"
else res="RESULT.json is missing: the run left no training result, so there is no best checkpoint to name"; rows="not known, because \`$JOB/training/RESULT.json\` is missing"; fi
HEAD="DONE"; [ $TRAINED = yes ] || HEAD="FAILED"
printf '%s\n' "**$HEAD, W45b, Training 5's second run (PC seat, $(date +%H:%M) Berlin, decisions 91–92), unread, \`codex/training5-run-20261209\` (\`$H\`):** ${RETRIED}clean checkout of main \`c2da5793\`, recipe \`essays\`, \`--restore-by $RR\`, cap 262 W; \`t5-run\` left as it was." \
"- **Run \`$JOB\`:** $(endline $JOB | cut -c1-400)." \
"- **Training:** $res." \
"- **Rows left out for length:** $rows." \
"- **The asking** (b12816 trial server, \`-c 12288 -np 3 --port 18803 --alias qwen --lora $JOB/converted/adapter-f16.gguf --lora-init-without-apply\`): \`REQUESTS-adapter-reformbill.jsonl\` (106, \`1adf7554…\`) → \`REPLIES-adapter-reformbill.jsonl\`: $ASK." \
"- **His server:** $( [ $PIN_OK = yes ] && echo 'back through the Windows starter, pin `1944b782…` matches' || echo '**NOT UP or pin differs**') at $(date +%H:%M), restore-by $RR. Cap 350 W after. The adapter stays on the PC, never loaded for him." | post
log "posted W45b"
