#!/bin/bash
# NEEDLE Training 6b, 11 December (Welt in the PC session, 11 Dec ~09:00: "yes to all, lets dtart training 6b right away").
# 1. Qwen4-35B-A3B writes three drafts an object in the sealed box (b12977, reasoning low), his server stopped meanwhile.
# 2. His server back through the Windows starter; the code chooses one draft an object (tools/needle_6b.py select) and builds
#    the rows through his server's /apply-template (rows).
# 3. Rehearsal (3 steps), then the run (recipe training6) through pc/run_training4.py, by day: restored by 23:00 Berlin.
# Hegel stays held (the Pi's HOLD condition is untouched); the adapter is never loaded for him.
# Run as root, detached. Log /home/ai/t6b/day.log. The checkout /home/ai/t6b/src must be clean at $COMMIT.
set -u
W=/home/ai/t6b; RS=$W/src; LOG=$W/day.log; JOBS=$W/jobs
COMMIT=$(cat $W/COMMIT); REQ=$W/req; ROWS=$W/rows; SEL=$W/sel
L=/home/ai/ladder; STEM=needle-6b; BOXOUT=$L/out/$STEM
Q4DIR=/mnt/c/AI/models/Qwen4-35B-A3B; Q4FILE=Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf
WT=/mnt/c/AI/projects/hegel-wt-t6b; BRANCH=codex/training6b-20261211; EXP=pc/exports/training6b-20261211
LIVEBIN=/home/ai/local-ai/llama/release-b11429/llama-b11429/llama-server
PIN=1944b782a1c3557851d1c3639e04e43072e6c2a6e8eff6e96978f96d6e48d6b0
RR=2026-12-11T22:00:00Z            # 23:00 Berlin, the day window's end (pc/run_training4.py DAY_END)
BOX_END=1830                        # the drafts stop by 18:30 Berlin, so the run starts before 20:00 (the day window's last start)
MIN_TRAIN=120                       # fewer chosen rows than this and nothing is trained
GIT="/mnt/c/Program Files/Git/cmd/git.exe"; GH="/mnt/c/Program Files/GitHub CLI/gh.exe"
export TZ=Europe/Berlin
log() { echo "[$(date +%FT%T)] $*" >> $LOG; }
asai() { su ai -s /bin/bash -c "$1"; }
hhmm() { date +%H%M | sed 's/^0*//'; }
health() { curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:$1/health; }
gpu_used() { nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -dc 0-9; }
argvcheck() {
  python3 - "$PIN" <<'PYEOF'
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
PYEOF
}
live_up() { [ "$(health 8082)" = 200 ] && argvcheck; }
start_live() {
  if live_up; then return 0; fi
  log "starting his server through the Windows starter"
  /mnt/c/Windows/System32/schtasks.exe /Run /TN "Hegel Qwen 8082 GPU" >> $LOG 2>&1
  for i in $(seq 1 80); do sleep 3; live_up && { log "his server answers, pin matches, gpu $(gpu_used) MiB"; return 0; }; done
  log "HIS SERVER DID NOT COME BACK"; return 1
}
wait_idle() {  # three quiet reads of his server, 10 s apart: no slot working, no connection open; at most 15 minutes
  local clear=0 busy="" conns="" i
  for i in $(seq 1 90); do
    busy=$(curl -s -m 5 http://127.0.0.1:8082/slots | python3 -c 'import sys,json;print(any(s.get("is_processing") for s in json.load(sys.stdin)))' 2>/dev/null)
    conns=$(ss -Htn state established '( sport = :8082 )' 2>/dev/null | wc -l)
    if [ "$busy" = "False" ] && [ "$conns" = 0 ]; then clear=$((clear+1)); else clear=0; fi
    [ $clear -ge 3 ] && { log "his server is idle"; return 0; }
    sleep 10
  done
  log "his server stayed busy for 15 minutes (slots busy: $busy, connections: $conns); handing over anyway"; return 0
}
stop_live() {  # his pinned server only, after it is idle; the starter's tmux sessions
  wait_idle
  argvcheck || { log "8082 is not the pinned live server: untouched"; return 1; }
  for s in $(asai 'tmux ls -F "#{session_name}" 2>/dev/null' | grep '^hegel-server-'); do asai "tmux kill-session -t $s"; done
  for i in $(seq 1 30); do pgrep -f "^$LIVEBIN" >/dev/null || break; sleep 1; done
  pgrep -f "^$LIVEBIN" >/dev/null && { log "his server would not stop"; return 1; }
  sleep 3; log "his server stopped; gpu $(gpu_used) MiB"; return 0
}
post() {
  local f=/mnt/c/Users/hendr/AppData/Local/Temp/t6b-post-$(date +%H%M%S).md
  { cat; echo; echo "---"; echo "🤖 Generated with [Claude Code](https://claude.com/claude-code)"; } > $f
  "$GH" pr comment 1 --repo weltogeisto/hegel-in-delhi --body-file "$(echo $f | sed 's#^/mnt/c#C:#; s#/#\\#g')" >> $LOG 2>&1
}
push() {  # MESSAGE -> short hash, or "push failed" (exports only, on the branch the code is on)
  ( cd $WT && "$GIT" fetch -q github >>$LOG 2>&1; "$GIT" merge -q --ff-only github/$BRANCH >>$LOG 2>&1
    "$GIT" add -A $EXP && "$GIT" -c user.name="Claude on the PC" -c user.email=noreply@anthropic.com commit -q -m "$1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -- $EXP >>$LOG 2>&1
    if "$GIT" push -q github HEAD:$BRANCH >>$LOG 2>&1; then "$GIT" rev-parse --short HEAD | tr -d '\r'; else echo "push failed"; fi )
}
gpu_watch() {  # each minute: log; on hardware thermal slowdown (0x40) or core > 83 C for 10 minutes: stop the trainer, else the box
  local hot=0 n=0 line t r
  while [ ! -f $W/WATCH-END ]; do
    line=$(nvidia-smi --query-gpu=timestamp,temperature.gpu,power.draw,utilization.gpu,memory.used,clocks.sm,clocks_throttle_reasons.active --format=csv,noheader 2>/dev/null)
    n=$((n+1)); [ $((n % 5)) = 1 ] && echo "$line" >> $W/gpu.log
    t=$(echo "$line" | cut -d, -f2 | tr -dc 0-9); r=$(echo "$line" | awk -F, '{print $NF}' | grep -o '0x[0-9a-fA-F]*'); r=${r:-0x0}
    if [ -n "$t" ] && [ "$t" -gt 83 ]; then hot=$((hot+1)); else hot=0; fi
    if [ $(( r & 0x40 )) != 0 ] || [ $hot -ge 10 ]; then
      echo "$line" >> $W/gpu.log
      if pkill -TERM -f "run_training4.py --intent .* --worker train"; then
        echo "GPUSTOP trainer $line" > $W/GPUSTOP; log "GPU STOP ($line): the trainer was stopped"; break
      fi
      if pkill -TERM -f "unshare --net --mount --pid"; then
        echo "GPUSTOP box $line" > $W/GPUSTOP; log "GPU STOP ($line): the box was stopped"; break
      fi
      log "GPU hot ($line) with nothing of ours running: watching on"; hot=0
    fi
    sleep 60
  done
}
finish() {
  touch $W/WATCH-END
  start_live || start_live
  log "the end; his server: $(live_up && echo 'answers, pin matches' || echo 'NOT UP')"
}
blocked() { printf '%s\n' "**BLOCKED, Training 6b (PC seat, $(date +%H:%M)):** $1 (\`/home/ai/t6b/day.log\`). His server: $(live_up && echo 'pinned, answers' || echo 'NOT UP'). Hegel stays held." | post; }

mkdir $W/run.lock 2>/dev/null || { echo "[$(date +%FT%T)] lock exists: nothing done" >> $LOG; exit 0; }
echo "$$ $(date +%FT%T)" > $W/run.lock/owner
trap finish EXIT
rm -f $W/WATCH-END $W/GPUSTOP
log "t6b started (pid $$), commit $COMMIT, restore by $RR"
( gpu_watch ) &

# --- the checkout and the requests, unchanged
ok=1
[ "$(cd $RS && git rev-parse HEAD)" = "$COMMIT" ] || ok=0
[ "$(cd $RS && git status --porcelain | wc -l)" = 0 ] || ok=0
for f in REQUESTS-6b OBJECTS; do
  want=$(grep "^$f " $W/REQ-SHA | cut -d' ' -f2); got=$(sha256sum $REQ/$f.jsonl | cut -d' ' -f1)
  log "$f.jsonl $got (pinned $want)"; [ -n "$want" ] && [ "$want" = "$got" ] || ok=0
done
[ $ok = 1 ] || { blocked "the checkout is not clean at \`${COMMIT:0:8}\` or the requests' hashes differ. Nothing run"; exit 1; }
mkdir -p $JOBS $SEL $ROWS && chown ai:ai $JOBS $SEL $ROWS
NREQ=$(wc -l < $REQ/REQUESTS-6b.jsonl)

# --- 1. the drafts in the sealed box
rm -f $L/req/REQUESTS-$STEM-*.jsonl
python3 /home/ai/w27/split.py split $REQ/REQUESTS-6b.jsonl 3 $L/req $STEM >> $LOG 2>&1
cp $L/req/extra-Q4M.args $L/req/extra-$STEM.args; chmod a+r $L/req/*
DRAFTS="not run"
if live_up || start_live; then
  left=$(( $(date -d "today ${BOX_END:0:2}:${BOX_END:2:2}" +%s) - $(date +%s) ))
  [ $left -ge 3600 ] || { blocked "less than an hour is left before $BOX_END for the drafts. Nothing run"; exit 1; }
  if stop_live; then
    log "BOX STARTS: $NREQ requests, at most $left s"
    printf '%s\n' "**START, Training 6b (PC seat, $(date +%H:%M) Berlin, Welt's word in the PC session 11 Dec ~09:00):** Qwen4-35B-A3B writes $NREQ drafts ($((NREQ / 3)) objects, three each) in the sealed box (b12977, reasoning low), until $BOX_END at the latest; then his server comes back, the code chooses one draft an object, and recipe \`training6\` trains on Qwen3.8-27B, restored by 23:00. Commit \`${COMMIT:0:8}\`. Hegel stays held; no adapter is loaded for him." | post
    BOX_NB=b12977 timeout --signal=TERM $left bash $L/box.sh $STEM $Q4DIR -- $Q4FILE fit 49152 3 $STEM qwen4 - \
      REQUESTS-$STEM-1.jsonl REQUESTS-$STEM-2.jsonl REQUESTS-$STEM-3.jsonl >> $LOG 2>&1; rc=$?
    log "box ended rc=$rc; replies $(cat $BOXOUT/REPLIES-$STEM-*.jsonl 2>/dev/null | wc -l) of $NREQ"
    DRAFTS="$(cat $BOXOUT/REPLIES-$STEM-*.jsonl 2>/dev/null | wc -l) of $NREQ replied (box rc $rc)"
  else
    blocked "his server could not be stopped for the box. Nothing run"; exit 1
  fi
fi
start_live || start_live
live_up || { blocked "his server did not come back after the box"; exit 1; }
[ -f $W/GPUSTOP ] && { blocked "the thermal rule stopped the box: $(cat $W/GPUSTOP)"; exit 1; }

# --- 2. the choice and the rows (his server's template)
mkdir -p $W/replies && cp $BOXOUT/REPLIES-$STEM-*.jsonl $W/replies/ 2>/dev/null; chown -R ai:ai $W/replies
asai "cd $RS && python3 -B tools/needle_6b.py select --requests $REQ/REQUESTS-6b.jsonl --replies $W/replies/REPLIES-$STEM-1.jsonl $W/replies/REPLIES-$STEM-2.jsonl $W/replies/REPLIES-$STEM-3.jsonl --objects $REQ/OBJECTS.jsonl --names $RS/pc/exports/needle-counter-20261211/NAMES.txt --out $SEL" >> $LOG 2>&1 \
  || { blocked "the choice of drafts failed"; exit 1; }
asai "cd $RS && python3 -B tools/needle_6b.py rows --chosen $SEL/CHOSEN-6b.jsonl --objects $REQ/OBJECTS.jsonl --out $ROWS --template-server http://127.0.0.1:8082" >> $LOG 2>&1 \
  || { blocked "the rows could not be built"; exit 1; }
NTRAIN=$(wc -l < $ROWS/TRAIN.jsonl); NHELD=$(wc -l < $ROWS/HELDOUT.jsonl)
log "rows: $NTRAIN train, $NHELD held out"
SELECTED=$(python3 -c "import json;d=json.load(open('$SEL/SELECT.json'));print(d['chosen'],'of',d['objects'],'objects chosen; refusals',d['reasons'])" 2>&1)
asai "cd $RS && python3 -B -c \"from pc import train_letters as t; tr,he=t.validate('$ROWS/TRAIN.jsonl','$ROWS/HELDOUT.jsonl'); print('rows valid:', len(tr), 'train,', len(he), 'held out')\"" >> $LOG 2>&1 \
  || { blocked "the rows did not validate"; exit 1; }
[ $NTRAIN -ge $MIN_TRAIN ] || { blocked "only $NTRAIN rows (at least $MIN_TRAIN are needed): $SELECTED. Nothing trained"; exit 1; }

REC=""
receipt() {
  local rec=$W/POWER-RECEIPT-$(date +%H%M%S).json
  asai "cd $RS && python3 -m pc.power_receipt --state /mnt/c/ProgramData/PCPowerGuard/state.json --out $rec --restore-by $RR" >> $LOG 2>&1
  chown ai:ai $rec 2>/dev/null
  python3 -c "import json,sys;sys.exit(0 if json.load(open('$rec'))['status']=='VERIFIED' else 1)" 2>/dev/null && { REC=$rec; return 0; }
  return 1
}
config() {  # OUT PI_RECEIPTS [PASSED_REHEARSAL]
  python3 - "$1" "$2" "$REC" "${3:-}" <<PYEOF
import json, sys
out, pi, rec, passed = sys.argv[1:5]
c = json.load(open('/home/ai/w27/cfg/machine-config.json'))
c.update(recipe_name='training6', train='$ROWS/TRAIN.jsonl', heldout='$ROWS/HELDOUT.jsonl', pi_receipts=pi, power_receipt=rec)
if passed: c['passed_rehearsal'] = passed
open(out, 'w').write(json.dumps(c, indent=1) + '\n')
PYEOF
  chown ai:ai $1
}
SHA=""
intent() {  # JOB CFG [rehearsal]
  local out
  out=$(asai "cd $RS && python3 -m pc.run_training4 --write-intent $JOBS/$1 --restore-by $RR ${3:+--rehearsal} < $2" 2>>$LOG)
  log "intent $1: $out"
  SHA=$(echo "$out" | python3 -c 'import sys,json;print(json.load(sys.stdin)["sha256"])' 2>/dev/null) || { SHA=""; return 1; }
  [ -n "$SHA" ]
}
launch() { asai "cd $RS && python3 -m pc.run_training4 --intent $JOBS/$1/INTENT.json --intent-sha256 $SHA" >> $LOG 2>&1; log "$1 ended: $(endline $1)"; }
endline() { [ -f $JOBS/$1/RUN-END.json ] || { echo "no RUN-END.json"; return; }
  python3 -c "import json;d=json.load(open('$JOBS/$1/RUN-END.json'));print(d['status'], (d.get('error') or '')[:300], (d.get('restoration_error') or '')[:200])" 2>&1; }

# --- 3. the rehearsal, then the run
RC=1; JOB=t6b-run
receipt || { blocked "no VERIFIED power receipt for restore-by $RR"; exit 1; }
config $W/cfg-rehearsal.json /home/faqts/hegel-eval/training6b-20261211-rehearsal
if intent t6b-rehearsal $W/cfg-rehearsal.json rehearsal; then
  wait_idle; log "REHEARSAL STARTS"; launch t6b-rehearsal
  if grep -q LETTERS_REHEARSAL_PASSED $JOBS/t6b-rehearsal/RUN-END.json 2>/dev/null && [ ! -f $W/GPUSTOP ]; then
    log "rehearsal passed"
    live_up || start_live
    receipt && config $W/cfg-$JOB.json /home/faqts/hegel-eval/training6b-20261211-run $JOBS/t6b-rehearsal/REHEARSAL.json
    live_up || start_live
    if [ -n "$REC" ] && intent $JOB $W/cfg-$JOB.json; then
      log "steps $(python3 -c "import json;d=json.load(open('$JOBS/$JOB/INTENT.json'));print(d['steps'],'of',d['upper_steps'])" 2>&1)"
      wait_idle; log "RUN STARTS $JOB"; launch $JOB
      grep -q LETTERS_TRAINED_SMOKE_VERIFIED_EVALUATION_PENDING $JOBS/$JOB/RUN-END.json 2>/dev/null && RC=0
    else blocked "no intent for the run: $(grep -a 'Error' $LOG | tail -1 | cut -c1-200)"; fi
  else blocked "the rehearsal did not pass: $(endline t6b-rehearsal | cut -c1-300)"; fi
else blocked "no rehearsal intent could be written: $(grep -a 'Error' $LOG | tail -1 | cut -c1-200)"; fi
touch $W/WATCH-END
start_live || start_live
PIN_OK=$(live_up && echo yes || echo no); log "his server after: pin ok $PIN_OK"

# --- exports, push, post
D=$WT/$EXP; mkdir -p $D/sel $D/rows
for j in t6b-rehearsal t6b-run; do
  [ -d $JOBS/$j ] || continue; mkdir -p $D/$j/training
  for f in INTENT.json RUN-BEGIN.json RUN-END.json REHEARSAL.json RESTORATION.json PHASE-B-END.json PHASE-C-END.json CONVERTED.json B-BUDGET.json C-BUDGET.json LETTERS-C-TIMING.json timing.jsonl; do [ -f $JOBS/$j/$f ] && cp $JOBS/$j/$f $D/$j/; done
  for f in RESULT.json TRAINING-LOG.jsonl; do [ -f $JOBS/$j/training/$f ] && cp $JOBS/$j/training/$f $D/$j/training/; done
  [ -f $JOBS/$j/converted/adapter-f16.gguf ] && sha256sum $JOBS/$j/converted/adapter-f16.gguf | sed "s#$JOBS/##" > $D/$j/ADAPTER-SHA256.txt
done
cp $SEL/SELECT.json $SEL/CHOSEN-6b.jsonl $D/sel/ 2>/dev/null; cp $ROWS/ROWS.json $D/rows/ 2>/dev/null
cp $REQ/REQUESTS.json $REQ/OBJECTS.json $D/ 2>/dev/null; [ -n "$REC" ] && cp $REC $D/ 2>/dev/null
cp $W/day.sh $D/; cp $LOG $D/day-log.txt; [ -f $W/gpu.log ] && cp $W/gpu.log $D/gpu-log.txt
H=$(push "Training 6b: Qwen4's drafts, the code's choice, rehearsal and run (recipe training6), unread")
RJ=$JOBS/$JOB/training/RESULT.json
if [ -f $RJ ]; then
  res=$(python3 -c "import json;d=json.load(open('$RJ'));print('steps',d.get('steps_run'),', stopped:',d.get('stopped'),', best by held-out loss: step',d.get('best_step'),'(held-out',round(d.get('best_heldout_loss') or 0,4),')')" 2>&1)
else res="RESULT.json is missing"; fi
HEAD="DONE"; [ $RC = 0 ] || HEAD="FAILED"
printf '%s\n' "**$HEAD, Training 6b (PC seat, $(date +%H:%M) Berlin), unread, \`$BRANCH\` (\`$H\`):** commit \`${COMMIT:0:8}\`, recipe \`training6\`, \`--restore-by $RR\`." \
"- **Drafts:** $DRAFTS; $SELECTED; rows $NTRAIN train, $NHELD held out." \
"- **Run \`$JOB\`:** $(endline $JOB | cut -c1-300). **Training:** $res." \
"- **GPU:** $( [ -f $W/GPUSTOP ] && echo "stopped by the thermal rule: $(cat $W/GPUSTOP)" || echo 'no thermal stop') (no power cap: the session is not elevated)." \
"- **His server:** $( [ $PIN_OK = yes ] && echo 'back through the Windows starter, pin `1944b782…` matches' || echo '**NOT UP or pin differs**'). Hegel stays held; the adapter stays on the PC, never loaded for him." | post
log "posted"
