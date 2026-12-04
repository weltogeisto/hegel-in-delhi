#!/bin/bash
# W27 (PR #1, cloud, 2 December; Welt, 3 December 22:10: "train overnight ... full freedom"): one chain, no live session needed.
#   1. Training 4: the rehearsal, then the run on main's frozen set (pc/run_training4.py; it pauses the Pi, stops and restores his server).
#   2. The adapter's 86 letters on a trial server (b12816, --lora, --lora-init-without-apply), then their translation on plain Qwen.
#   3. The swapped ladder arms Q5, QN, G4, HM, MG, each in the sealed box (/home/ai/ladder/box.sh).
#   4. His server restored through the Windows starter and its pin checked by 08:15 Berlin, whatever failed.
#   5. Results pushed from the Windows side and a DONE posted on PR #1.
# Run as root in WSL. Log: /home/ai/w27/chain.log
set -u
W=/home/ai/w27; SRC=$W/src; L=/home/ai/ladder; LOG=$W/chain.log; GPU=$W/gpu.csv; STOPF=$W/STOP
NB=b12816; R=/home/ai/local-ai/llama/release-$NB
NEWBIN=$R/llama-$NB/llama-server; NEWCUDA=$R/cudart-llama-$NB-bin-ubuntu-cuda-12.8-x64/cudart-llama-$NB-bin-ubuntu-cuda-12.8-x64
LIVEBIN=/home/ai/local-ai/llama/release-b11429/llama-b11429/llama-server
BASE=/mnt/c/AI/models/Qwen3.8-27B/Qwen3.8-27B-UD-Q4_K_M.gguf
PIN=1944b782a1c3557851d1c3639e04e43072e6c2a6e8eff6e96978f96d6e48d6b0
RESTORE_BY=2026-12-04T07:15:00Z          # 08:15 Berlin
INST=$SRC/pc/exports/voice4-instrument-20261124
LAD=$W/ladder-req      # the request files of codex/writer-ladder-20261129 (a3b6929b), copied
export TZ=Europe/Berlin
log() { echo "[$(date +%FT%T)] $*" >> $LOG; }
asai() { su ai -s /bin/bash -c "$1"; }
hhmm() { echo $((10#$(date +%H%M))); }
night_left() {   # whole minutes until the next 08:15 Berlin
  local now t; now=$(date +%s); t=$(date -d "08:15" +%s); [ $t -le $now ] && t=$(date -d "tomorrow 08:15" +%s); echo $(( (t-now)/60 )); }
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
start_live() {   # only through the Windows starter (never from inside this WSL session)
  if live_up; then return 0; fi
  log "starting his server through the Windows starter"
  /mnt/c/Windows/System32/schtasks.exe /Run /TN "Hegel Qwen 8082 GPU" >> $LOG 2>&1
  for i in $(seq 1 80); do sleep 3; live_up && { log "his server answers, pin matches, gpu $(gpu_used) MiB"; return 0; }; done
  log "HIS SERVER DID NOT COME BACK"; return 1
}
stop_live() {    # waits for idle slots; refuses at 07:30
  local clear=0
  while [ $clear -lt 3 ]; do
    busy=$(curl -s -m 5 http://127.0.0.1:8082/slots | python3 -c 'import sys,json;print(any(s.get("is_processing") for s in json.load(sys.stdin)))' 2>/dev/null)
    if [ "$busy" = "False" ]; then clear=$((clear+1)); else clear=0; [ $(hhmm) -lt 2000 ] && [ $(hhmm) -ge 730 ] && { log "live still busy at 07:30: untouched"; return 1; }; fi
    sleep 10
  done
  argvcheck || { log "8082 is not the pinned live server: untouched"; return 1; }
  for s in $(asai 'tmux ls -F "#{session_name}" 2>/dev/null' | grep '^hegel-server-'); do asai "tmux kill-session -t $s"; done
  for i in $(seq 1 30); do pgrep -f "^$LIVEBIN" >/dev/null || break; sleep 1; done
  pgrep -f "^$LIVEBIN" >/dev/null && { log "live server would not stop"; return 1; }
  sleep 3; log "his server stopped; gpu $(gpu_used) MiB"; return 0
}
finish() {
  start_live || start_live
  kill $GPUPID 2>/dev/null
  log "the end; his server: $(live_up && echo 'answers, pin matches' || echo 'NOT UP')"
  bash $W/report.sh >> $LOG 2>&1
}
trap finish EXIT

# --- 0. the GPU, logged each minute; STOP on 0x40 or core > 83 C for 10 minutes in a row
( hot=0; while true; do
    line=$(nvidia-smi --query-gpu=timestamp,temperature.gpu,power.draw,utilization.gpu,clocks.sm,clocks_throttle_reasons.active,memory.used --format=csv,noheader)
    echo "$line" >> $GPU
    t=$(echo "$line" | cut -d, -f2 | tr -dc 0-9); th=$(echo "$line" | cut -d, -f6 | tr -d ' ')
    if [ "${t:-0}" -gt 83 ] || [ $(( ${th:-0} & 0x40 )) -ne 0 ]; then hot=$((hot+1)); else hot=0; fi
    [ $hot -ge 10 ] && [ ! -e $STOPF ] && { echo "hot for 10 minutes: $line" > $STOPF; }
    sleep 60
  done ) &
GPUPID=$!
log "chain begins; power limit $(nvidia-smi --query-gpu=power.limit --format=csv,noheader); his server: $(live_up && echo 'pinned, answers' || echo 'NOT UP')"

# interop and the Pi must answer before anything is touched
if ! asai "/mnt/c/Windows/System32/OpenSSH/ssh.exe -i C:/Users/hendr/.ssh/gondolin_key -o BatchMode=yes -o ConnectTimeout=15 faqts@gondolin true" >> $LOG 2>&1; then
  log "the Pi does not answer through interop: nothing started"; exit 1; fi
live_up || { log "his server is not the pinned one before the night: nothing started"; exit 1; }

# --- 1. Training 4
t4() {  # JOBNAME CONFIG [rehearsal]
  local out; out=$(asai "cd $SRC && python3 -m pc.run_training4 --write-intent $W/jobs/$1 --restore-by $RESTORE_BY ${3:+--rehearsal} < $2" 2>>$LOG)
  log "intent $1: $out"
  local sha; sha=$(echo "$out" | python3 -c 'import sys,json;print(json.load(sys.stdin)["sha256"])' 2>/dev/null) || return 1
  asai "cd $SRC && python3 -m pc.run_training4 --intent $W/jobs/$1/INTENT.json --intent-sha256 $sha" >> $LOG 2>&1
  log "$1 ended: $(python3 -c "import json;d=json.load(open('$W/jobs/$1/RUN-END.json'));print(d['status'], d.get('error') or '', d.get('restoration_error') or '')" 2>&1)"
}
mkdir -p $W/jobs && chown ai:ai $W/jobs
T4OK=no
t4 t4-rehearsal $W/cfg/machine-config.json rehearsal
if grep -q LETTERS_REHEARSAL_PASSED $W/jobs/t4-rehearsal/RUN-END.json 2>/dev/null; then
  python3 - <<EOF
import json
c = json.load(open('$W/cfg/machine-config.json'))
c.update(passed_rehearsal='$W/jobs/t4-rehearsal/REHEARSAL.json', pi_receipts='/home/faqts/hegel-eval/training4-20261203-night')
open('$W/cfg/machine-config-night.json', 'w').write(json.dumps(c, indent=1) + '\n')
EOF
  chown ai:ai $W/cfg/machine-config-night.json
  t4 t4-night $W/cfg/machine-config-night.json
  grep -q LETTERS_TRAINED_SMOKE_VERIFIED_EVALUATION_PENDING $W/jobs/t4-night/RUN-END.json 2>/dev/null && T4OK=yes
else
  log "the rehearsal did not pass: no training run tonight"
fi
live_up || start_live

# --- 2. the adapter's letters, then their translation on plain Qwen
ADAPTER=$W/jobs/t4-night/converted/adapter-f16.gguf
if [ $T4OK = yes ] && [ -s $ADAPTER ] && [ $(night_left) -ge 90 ] && [ ! -e $STOPF ]; then
  if stop_live; then
    asai "tmux new-session -d -s w27-adapter -c /home/ai 'exec env LD_LIBRARY_PATH=$NEWCUDA $NEWBIN -m $BASE -ngl 99 -c 12288 -np 3 --host 127.0.0.1 --port 18803 --alias qwen --lora $ADAPTER --lora-init-without-apply >> $W/adapter-server.log 2>&1'"
    for i in $(seq 1 80); do [ "$(health 18803)" = 200 ] && break; sleep 3; done
    if [ "$(health 18803)" = 200 ] && [ "$(gpu_used)" -ge 12000 ]; then
      log "adapter server ready: $(curl -s http://127.0.0.1:18803/lora-adapters | tr -d '\n' | cut -c1-200); gpu $(gpu_used) MiB"
      asai "mkdir -p $W/letters && timeout $(( ($(night_left)-45)*60 )) python3 $W/complete.py $INST/REQUESTS-adapter.jsonl 18803 $W/letters/job-adapter $W/letters/REPLIES-adapter.jsonl 3" >> $LOG 2>&1
      log "letters: $(cat $W/letters/job-adapter/LEDGER.json 2>/dev/null | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["replied"],"of",d["requests"],"complete",d["complete"],d["stop_types"],len(d["failed"]),"failed")')"
    else
      log "adapter server not ready (health $(health 18803), gpu $(gpu_used) MiB)"; tail -5 $W/adapter-server.log >> $LOG
    fi
    asai "tmux kill-session -t w27-adapter" 2>/dev/null; sleep 5
    start_live
    if [ -s $W/letters/REPLIES-adapter.jsonl ] && live_up; then
      cp $W/letters/REPLIES-adapter.jsonl $INST/REPLIES-adapter.jsonl && chown ai:ai $INST/REPLIES-adapter.jsonl
      asai "cd $SRC && python3 tools/voice4.py translate-adapter --folder pc/exports/voice4-instrument-20261124" >> $LOG 2>&1
      asai "cd $W/letters && python3 $W/split.py split $INST/REQUESTS-translate-adapter.jsonl 3 $W/letters translate-adapter" >> $LOG 2>&1
      for k in 1 2 3; do
        asai "cd $SRC && python3 tools/run_requests.py --requests $W/letters/REQUESTS-translate-adapter-$k.jsonl --server http://127.0.0.1:8082 --job $W/letters/job-translate-$k --out $W/letters/REPLIES-translate-adapter-$k.jsonl --night --slot $((k-1)) --timeout 900" >> $W/letters/translate-$k.out 2>&1 &
      done
      wait
      asai "python3 $W/split.py join $INST/REQUESTS-translate-adapter.jsonl $W/letters/REPLIES-translate-adapter.jsonl $W/letters/REPLIES-translate-adapter-1.jsonl $W/letters/REPLIES-translate-adapter-2.jsonl $W/letters/REPLIES-translate-adapter-3.jsonl" >> $LOG 2>&1
      log "translations: $(wc -l < $W/letters/REPLIES-translate-adapter.jsonl 2>/dev/null || echo none)"
    fi
  fi
else
  log "letters skipped (trained: $T4OK, minutes left: $(night_left))"
fi

# --- 3. the swapped ladder arms, each in the sealed box
arm() {  # ARM DIR FILE ALIAS TEMPLATE
  local A=$1 DIR=$2 FILE=$3 AL=$4 TPL=$5 left rc parts np ctx
  for f in $L/req/REQUESTS-ladder-$A-*.jsonl; do [ -e "$f" ] && rm -f "$f"; done
  left=$(( $(night_left) - 35 ))
  [ $left -lt 40 ] && { log "$A: not started, $left minutes left"; return 1; }
  [ -e $STOPF ] && { log "$A: not started, STOP: $(cat $STOPF)"; return 1; }
  for try in "49152 3" "32768 2"; do
    set -- $try; ctx=$1; np=$2
    python3 $W/split.py split $LAD/REQUESTS-ladder-$A.jsonl $np $L/req ladder-$A >> $LOG
    parts=""; for k in $(seq 1 $np); do parts="$parts REQUESTS-ladder-$A-$k.jsonl"; done
    chmod a+r $L/req/*.jsonl
    log "$A: box with -c $ctx -np $np, at most $left minutes"
    timeout --signal=TERM $((left*60)) bash $L/box.sh arm-$A-$np $DIR -- $FILE 99 $ctx $np $A $AL $TPL $parts >> $LOG 2>&1; rc=$?
    log "$A: box ended rc=$rc"
    [ $rc -ne 5 ] && [ $rc -ne 6 ] && break       # 5: server not healthy, 6: not on the GPU: try fewer slots
    rm -f $L/req/REQUESTS-ladder-$A-*.jsonl
  done
  local o=$L/out/arm-$A-$np; mkdir -p $W/ladder
  python3 $W/split.py join $LAD/REQUESTS-ladder-$A.jsonl $W/ladder/REPLIES-ladder-$A.jsonl $(for k in $(seq 1 $np); do echo $o/REPLIES-ladder-$A-$k.jsonl; done) >> $LOG 2>&1
  log "$A: $( [ -s $W/ladder/REPLIES-ladder-$A.jsonl ] && echo "44 of 44 joined" || echo "INCOMPLETE")"
  cp -r $o $W/ladder/ 2>/dev/null
}
if [ $(night_left) -ge 75 ] && [ ! -e $STOPF ] && stop_live; then
  tr -d '\r' < /mnt/c/AI/projects/hegel-wt-localmind/pc/exports/writer-ladder-20261129/templates/Q4live.chat_template.jinja > $L/req/qwen-live.jinja; chmod a+r $L/req/qwen-live.jinja
  arm Q5 /mnt/c/AI/models/Qwen3.8-27B Qwen3.8-27B-UD-Q5_K_M.gguf qwen -
  arm QN /mnt/c/AI/models/Qwen3.8-27B-UD31 Qwen3.8-27B-UD-Q4_K_M.gguf qwen -
  arm G4 /mnt/c/AI/models/Gemma-4-31B gemma-4-31B_q4_0-it.gguf gemma -
  arm HM /mnt/c/AI/models/Hemmingway-1 Altworld_Hemmingway-1-Q4_K_M.gguf qwen qwen-live.jinja
  arm MG /mnt/c/AI/models/Muse-Glimmer-30B Muse-Glimmer-30B-KQuant-17GB-Q4_K_M.gguf muse -
else
  log "arms not started (minutes left $(night_left))"
fi
exit 0
