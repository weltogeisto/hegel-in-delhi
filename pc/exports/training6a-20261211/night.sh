#!/bin/bash
# NEEDLE Training 6a, night of 10-11 December (Welt in this session, 10 Dec ~23:00: "full permission for the trsinings tonight").
# Rehearsal (3 steps), then the run (recipe training6), through pc/run_training4.py; his server back through the Windows starter after.
# Hegel stays held (the Pi's HOLD condition is untouched); the adapter is never loaded for him.
# Run as root, detached. Log /home/ai/t6a/night.log. The checkout /home/ai/t6a/src must be clean at $COMMIT.
set -u
W=/home/ai/t6a; RS=$W/src; LOG=$W/night.log; JOBS=$W/jobs
COMMIT=$(cat $W/COMMIT); ROWS=$W/rows
WT=/mnt/c/AI/projects/hegel-wt-t6a; BRANCH=codex/training6a-20261211
LIVEBIN=/home/ai/local-ai/llama/release-b11429/llama-b11429/llama-server
PIN=1944b782a1c3557851d1c3639e04e43072e6c2a6e8eff6e96978f96d6e48d6b0
RR=2026-12-11T07:15:00Z            # 08:15 Berlin, the latest night end (pc/run_training4.py NIGHT_END)
GIT="/mnt/c/Program Files/Git/cmd/git.exe"; GH="/mnt/c/Program Files/GitHub CLI/gh.exe"
export TZ=Europe/Berlin
log() { echo "[$(date +%FT%T)] $*" >> $LOG; }
asai() { su ai -s /bin/bash -c "$1"; }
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
post() {
  local f=/mnt/c/Users/hendr/AppData/Local/Temp/t6a-post-$(date +%H%M%S).md
  { cat; echo; echo "---"; echo "🤖 Generated with [Claude Code](https://claude.com/claude-code)"; } > $f
  "$GH" pr comment 1 --repo weltogeisto/hegel-in-delhi --body-file "$(echo $f | sed 's#^/mnt/c#C:#; s#/#\\#g')" >> $LOG 2>&1
}
push() {  # MESSAGE -> short hash, or "push failed" (exports only, on the branch the code is on)
  ( cd $WT && "$GIT" fetch -q github >>$LOG 2>&1; "$GIT" merge -q --ff-only github/$BRANCH >>$LOG 2>&1
    "$GIT" add -A pc/exports/training6a-20261211 && "$GIT" -c user.name="Claude on the PC" -c user.email=noreply@anthropic.com commit -q -m "$1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -- pc/exports/training6a-20261211 >>$LOG 2>&1
    if "$GIT" push -q github HEAD:$BRANCH >>$LOG 2>&1; then "$GIT" rev-parse --short HEAD | tr -d '\r'; else echo "push failed"; fi )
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
WATCH=""
gpu_watch() {  # each minute: log; stop the trainer on hardware thermal slowdown (0x40) or core > 83 C for 10 minutes in a row
  local hot=0 n=0 line t r
  while [ ! -f $W/WATCH-END ]; do
    line=$(nvidia-smi --query-gpu=timestamp,temperature.gpu,power.draw,utilization.gpu,memory.used,clocks.sm,clocks_throttle_reasons.active --format=csv,noheader 2>/dev/null)
    n=$((n+1)); [ $((n % 5)) = 1 ] && echo "$line" >> $W/gpu.log
    t=$(echo "$line" | cut -d, -f2 | tr -dc 0-9); r=$(echo "$line" | awk -F, '{print $NF}' | grep -o '0x[0-9a-fA-F]*'); r=${r:-0x0}
    if [ -n "$t" ] && [ "$t" -gt 83 ]; then hot=$((hot+1)); else hot=0; fi
    if [ $(( r & 0x40 )) != 0 ] || [ $hot -ge 10 ]; then
      echo "$line" >> $W/gpu.log
      if pkill -TERM -f "run_training4.py --intent .* --worker train"; then
        echo "GPUSTOP $line" > $W/GPUSTOP; log "GPU STOP ($line): the trainer was stopped"; break
      fi
      log "GPU hot ($line) with no trainer running: watching on"; hot=0
    fi
    sleep 60
  done
}
finish() {
  touch $W/WATCH-END
  start_live || start_live
  log "the end; his server: $(live_up && echo 'answers, pin matches' || echo 'NOT UP')"
}

mkdir $W/run.lock 2>/dev/null || { echo "[$(date +%FT%T)] lock exists: nothing done" >> $LOG; exit 0; }
echo "$$ $(date +%FT%T)" > $W/run.lock/owner
trap finish EXIT
rm -f $W/WATCH-END $W/GPUSTOP
log "t6a started (pid $$), commit $COMMIT, restore by $RR"
( gpu_watch ) & WATCH=$!

# --- the checkout and the rows, unchanged
ok=1
[ "$(cd $RS && git rev-parse HEAD)" = "$COMMIT" ] || ok=0
[ "$(cd $RS && git status --porcelain | wc -l)" = 0 ] || ok=0
for f in TRAIN HELDOUT; do         # the hashes pinned when the rows were read (ROWS-SHA), not the ones beside them
  want=$(grep "^$f " $W/ROWS-SHA | cut -d' ' -f2); got=$(sha256sum $ROWS/$f.jsonl | cut -d' ' -f1)
  log "$f.jsonl $got (pinned $want)"; [ -n "$want" ] && [ "$want" = "$got" ] || ok=0
done
[ $ok = 1 ] || { printf '%s\n' "**BLOCKED, Training 6a (PC seat, $(date +%H:%M)):** the checkout is not clean \`${COMMIT:0:8}\` or the rows' hashes differ (\`/home/ai/t6a/night.log\`). Nothing trained." | post; exit 1; }
mkdir -p $JOBS && chown ai:ai $JOBS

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
cause() { [ -f $JOBS/$1/RUN-END.json ] && python3 -c "import json;d=json.load(open('$JOBS/$1/RUN-END.json'));print(d['status'], d.get('error') or '')" 2>&1; }
blocked() { printf '%s\n' "**BLOCKED, Training 6a (PC seat, $(date +%H:%M)):** $1 (\`/home/ai/t6a/night.log\`). His server: $(live_up && echo 'pinned, answers' || echo 'NOT UP'). Hegel stays held." | post; }

# --- the rehearsal
live_up || start_live
receipt || { blocked "no VERIFIED power receipt for restore-by $RR"; exit 1; }
config $W/cfg-rehearsal.json /home/faqts/hegel-eval/training6a-20261211-rehearsal
intent t6a-rehearsal $W/cfg-rehearsal.json rehearsal || { blocked "no rehearsal intent could be written"; exit 1; }
wait_idle
log "REHEARSAL STARTS"
launch t6a-rehearsal
grep -q LETTERS_REHEARSAL_PASSED $JOBS/t6a-rehearsal/RUN-END.json 2>/dev/null || { blocked "the rehearsal did not pass: $(endline t6a-rehearsal | cut -c1-300)"; exit 1; }
log "rehearsal passed"

# --- the run, and one retry for a cause outside the training if it can still finish
run_once() {  # JOB PI
  [ -f $W/GPUSTOP ] && { log "GPUSTOP present: no run"; return 2; }
  live_up || start_live
  receipt || { blocked "no VERIFIED power receipt for $1"; return 2; }
  config $W/cfg-$1.json $2 $JOBS/t6a-rehearsal/REHEARSAL.json
  live_up || start_live
  intent $1 $W/cfg-$1.json || { blocked "no intent for $1: $(grep -a 'Error' $LOG | tail -1 | cut -c1-200)"; return 2; }
  log "steps $(python3 -c "import json;d=json.load(open('$JOBS/$1/INTENT.json'));print(d['steps'],'of',d['upper_steps'])" 2>&1)"
  printf '%s\n' "**START, Training 6a (PC seat, $(date +%H:%M) Berlin, Welt's word in the PC session 10 Dec ~23:00):** \`$1\`, commit \`${COMMIT:0:8}\`, recipe \`training6\` (r16, alpha 32, lr 2e-4, one pass, goldfish, seq 1536), \`--restore-by $RR\`, intent \`${SHA:0:8}…\`; the rehearsal passed. Hegel stays held; no adapter is loaded for him." | post
  wait_idle
  log "RUN STARTS $1"
  launch $1
  grep -q LETTERS_TRAINED_SMOKE_VERIFIED_EVALUATION_PENDING $JOBS/$1/RUN-END.json 2>/dev/null && return 0
  return 1
}
JOB=t6a-run; run_once t6a-run /home/faqts/hegel-eval/training6a-20261211-run; rc=$?
RETRIED=""
if [ $rc = 1 ] && [ ! -f $W/GPUSTOP ]; then
  err=$(cause t6a-run)
  # outside causes only, at the handover or from the power state; never a stop by signal ("interrupted; restore and never
  # restart") and never after a failed restoration (the Pi's timer may still be paused)
  if ! echo "$err" | grep -qiE 'interrupted|RESTORATION_FAILED' && echo "$err" | grep -qiE 'power state changed|pending shutdown|new boot|WSL boot changed|must be serving before handover|has an active call|active original connection preserved'; then
    left=$(( $(date -u -d $RR +%s) - $(date +%s) ))
    if [ $left -ge 12600 ]; then
      log "outside cause ($err); retrying as t6a-run2"; RETRIED="t6a-run failed outside the training ($(echo $err | cut -c1-120)); "
      JOB=t6a-run2; run_once t6a-run2 /home/faqts/hegel-eval/training6a-20261211-run2; rc=$?
    fi
  fi
fi
touch $W/WATCH-END
start_live || start_live
PIN_OK=$(live_up && echo yes || echo no); log "his server after: pin ok $PIN_OK"

# --- exports, push, post
D=$WT/pc/exports/training6a-20261211; mkdir -p $D
for j in t6a-rehearsal t6a-run t6a-run2; do
  [ -d $JOBS/$j ] || continue; mkdir -p $D/$j/training
  for f in INTENT.json RUN-BEGIN.json RUN-END.json REHEARSAL.json RESTORATION.json PHASE-B-END.json PHASE-C-END.json CONVERTED.json B-BUDGET.json C-BUDGET.json LETTERS-C-TIMING.json timing.jsonl; do [ -f $JOBS/$j/$f ] && cp $JOBS/$j/$f $D/$j/; done
  for f in RESULT.json TRAINING-LOG.jsonl; do [ -f $JOBS/$j/training/$f ] && cp $JOBS/$j/training/$f $D/$j/training/; done
  [ -f $JOBS/$j/converted/adapter-f16.gguf ] && sha256sum $JOBS/$j/converted/adapter-f16.gguf | sed "s#$JOBS/##" > $D/$j/ADAPTER-SHA256.txt
done
cp $ROWS/ROWS.json $D/; [ -n "$REC" ] && cp $REC $D/ 2>/dev/null
cp $W/night.sh $D/; cp $LOG $D/night-log.txt; [ -f $W/gpu.log ] && cp $W/gpu.log $D/gpu-log.txt
H=$(push "Training 6a: rehearsal and run ($JOB, recipe training6), unread")
RJ=$JOBS/$JOB/training/RESULT.json
if [ -f $RJ ]; then
  res=$(python3 -c "import json;d=json.load(open('$RJ'));print('steps',d.get('steps_run'),', stopped:',d.get('stopped'),', best by held-out loss: step',d.get('best_step'),'(held-out',round(d.get('best_heldout_loss') or 0,4),')')" 2>&1)
else res="RESULT.json is missing"; fi
HEAD="DONE"; [ $rc = 0 ] || HEAD="FAILED"
printf '%s\n' "**$HEAD, Training 6a (PC seat, $(date +%H:%M) Berlin), unread, \`$BRANCH\` (\`$H\`):** ${RETRIED}commit \`${COMMIT:0:8}\`, recipe \`training6\`, \`--restore-by $RR\`." \
"- **Run \`$JOB\`:** $(endline $JOB | cut -c1-300)." \
"- **Training:** $res." \
"- **GPU:** $( [ -f $W/GPUSTOP ] && echo "stopped by the thermal rule: $(cat $W/GPUSTOP)" || echo 'no thermal stop') (no power cap: the session is not elevated)." \
"- **His server:** $( [ $PIN_OK = yes ] && echo 'back through the Windows starter, pin `1944b782…` matches' || echo '**NOT UP or pin differs**'). Hegel stays held; the adapter stays on the PC, never loaded for him." | post
log "posted"
