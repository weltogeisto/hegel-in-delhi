#!/bin/bash
# The HEGEL_TALK_SCENE rehearsal (pc/TALK-SCENE.md, "Before it goes on"), on Welt's "go" in the PC session, 29 November about 00:05
# Berlin. One-day runs, the switch off and on, from two saved mornings: Day 54 (shadow b969580c, 2026-11-24, Guru Nanak Jayanti, his
# talk at the IIC at 18:30) and Day 60 (shadow f1e9a625, 2026-11-30, no holiday, no talk). Six seeds a morning and arm: 24 futures.
# Main's engine; every other switch as the Pi runs. Three at once, the next in whichever slot frees first. The live server never
# restarted; prompt cache off, phone cache frozen, no feeds, no network but 8082. Night 4's stops and GPU rule. Every call timed.
export MSYS_NO_PATHCONV=1
SP=/c/Users/hendr/AppData/Local/Temp/claude/cd74254ce8d0a965/206bd0ad-34b9-4f26-88b8-6e818bc0ce46/scratchpad
WSP=/mnt/c/Users/hendr/AppData/Local/Temp/claude/cd74254ce8d0a965/206bd0ad-34b9-4f26-88b8-6e818bc0ce46/scratchpad
REPO=/c/AI/projects/hegel-in-delhi; BRANCH=codex/talk-scene-rehearsal-20261129; DEST=pc/exports/talk-scene-rehearsal-20261129
BR=$SP/talk-branch; WDEST=$WSP/talk-branch/$DEST; LOG=$SP/talk.log; DONEF=$SP/talk-done.txt; STOPF=$SP/talk-stopped.txt
STARTF=$SP/talk-started.txt; POSTF=$SP/talk-DONE.md
MODEL_SHA=322e194ff79741c7baa497c240f677f54b201b0efab44ca8e50f122b39123482
M54=b969580ce0aef4d56a243116a334acc5bf9abc05; M60=f1e9a625d876ec1c6e12c9b3da6a8e6fab88f8f5
ARMS=(off54 on54 off60 on60); SEEDS=(1831 2718 4242 3141 5772 6931)
QUEUE=(); for s in "${SEEDS[@]}"; do for a in "${ARMS[@]}"; do QUEUE+=("$a-$s"); done; done; MAXRUN=3
date_of() { case $1 in *54) echo 2026-11-24;; *60) echo 2026-11-30;; esac; }
W() { wsl.exe -d Ubuntu-24.04 -u ai -- "$@" < /dev/null; }
log() { echo "[$(date +%FT%T)] $*" | tee -a "$LOG"; }
hhmm() { echo $((10#$(date +%H%M))); }
morning_side() { [ "$(hhmm)" -lt 2000 ]; }
blocked() { printf '**BLOCKED, the HEGEL_TALK_SCENE rehearsal (PC seat, %s Berlin):** %s\n' "$(date +%H:%M)" "$1" > "$POSTF"; log "BLOCKED: $1"; exit 1; }
up() { [ "$(curl -s -m 10 -o /dev/null -w '%{http_code}' http://127.0.0.1:8082/health)" = 200 ]; }
check8082() {
  for t in 1 2 3; do up && return 0; sleep 20; done
  log "8082 does not answer ($1): the Windows starter"
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'C:\hegel\scripts\Start-HegelQwen8082.ps1' >> "$LOG" 2>&1
  sleep 120; up && { log "8082 answers after the Windows starter"; return 2; }; log "8082 still down"; return 1; }
maxsecs() { python -c "
import datetime as d
n=d.datetime.now(); s=n.replace(hour=7,minute=50,second=0,microsecond=0)
s = s if n < s else s + d.timedelta(days=1)
print(int((s-n).total_seconds()))"; }
ndays() { W ls /home/ai/talk/$1/futures/$2/days/ 2>/dev/null | grep -c '^2026-'; }
started() { grep -q "^start $1-$2$" "$STARTF" 2>/dev/null; }
running() { started $1 $2 && ! grep -q "^$1-$2 " "$DONEF" 2>/dev/null; }
nrunning() { local n=0 f; for f in "${QUEUE[@]}"; do running ${f%-*} ${f#*-} && n=$((n+1)); done; echo $n; }
stop_future() {
  running $1 $2 || return 0
  grep -q "^$1-$2 " "$STOPF" 2>/dev/null || echo "$1-$2 $3" >> "$STOPF"
  log "stop $1-$2: $3"; W pkill -TERM -f "talk/$1/night4_run.py $2" >/dev/null 2>&1; }
start_future() {  # ARM SEED
  echo "start $1-$2" >> "$STARTF"
  ( W env NIGHT2_BASE=/home/ai/talk/$1 NIGHT2_DATE=$(date_of $1) NIGHT2_DAYS=1 bash /home/ai/talk/$1/night4_run.sh $2 $(maxsecs) >> "$SP/talk-runs.log" 2>&1; echo "$1-$2 $?" >> "$DONEF" ) &
  log "start $1 $2"; sleep 20; }
finish_one() {  # ARM SEED
  local how; how=$(grep "^$1-$2 " "$STOPF" 2>/dev/null | head -1 | cut -d' ' -f2-); printf '%s' "$how" > "$SP/talk-how-$1-$2.txt"
  W env NIGHT2_BASE=/home/ai/talk/$1 NIGHT2_DATE=$(date_of $1) python3 /home/ai/talk/$1/night4_finish.py $2 "$WDEST/$1" live "$WSP/talk-how-$1-$2.txt" 2>&1 | tail -1 | tee -a "$LOG" | sed -n 's/^FINISH //p' > "$SP/talk-finish-$1-$2.json"; }
days_line() {
  local a n=0 c=0 f
  for f in "$SP"/talk-finish-*.json; do
    [ -s "$f" ] || continue; n=$((n+1))
    python -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d['days_complete']>=1 else 1)" "$(cygpath -m "$f")" 2>/dev/null && c=$((c+1))
  done; echo "$c of $n finished futures have their day complete"; }
commit_push() {
  cp "$GPULOG" "$BR/$DEST/gpu-log.csv" 2>/dev/null; cp "$LOG" "$BR/$DEST/night.txt"
  for a in "${ARMS[@]}"; do
    mkdir -p "$BR/$DEST/$a"
    for f in MORNING.json SERVER.json SWITCHES.json ENGINE; do W cp /home/ai/talk/$a/$f $WDEST/$a/$f 2>>"$LOG"; done
  done
  cp "$SP"/talk.sh "$SP"/talk_setup.py "$SP"/night4_run.py "$SP"/night4_run.sh "$SP"/night4_finish.py "$BR/$DEST/" 2>/dev/null
  (cd "$BR" && git add $DEST && { git diff --cached --quiet || git -c user.name="Claude on the PC" -c user.email=noreply@anthropic.com commit -q -m "The HEGEL_TALK_SCENE rehearsal: $1, unread

pc/TALK-SCENE.md, \"Before it goes on\", on Welt's \"go\" of 29 November: one-day runs, the switch off and on, from Day 54's saved
morning (shadow ${M54:0:7}: Guru Nanak Jayanti, his talk at the IIC) and Day 60's (shadow ${M60:0:7}: neither), six seeds each; main's
engine $ECOMMIT, every other switch as the Pi runs; the live server, never restarted. $(days_line). Evaluation only; nothing here
becomes training data or reaches his world.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"; } && git push -q -u github $BRANCH 2>>"$LOG" && log "pushed $(git rev-parse --short HEAD): $1") || log "commit/push failed: $1"; }
GPULOG=$SP/talk-gpu.csv; GSTOPF=$SP/talk-gpustop; ONEF=$SP/talk-one
gpu_logger() {
  local n=0 hot=0 cont=0 line T R b20 b40
  echo "timestamp,temp,power,util,sm,throttle" > "$GPULOG"
  while :; do
    line=$(nvidia-smi --query-gpu=timestamp,temperature.gpu,power.draw,utilization.gpu,clocks.sm,clocks_throttle_reasons.active --format=csv,noheader 2>/dev/null | head -1)
    T=$(echo "$line" | cut -d, -f2 | tr -dc 0-9); R=$(echo "$line" | awk -F, '{print $NF}' | tr -d ' \r')
    [ $((n % 5)) = 0 ] && echo "$line" >> "$GPULOG"
    if [ "${T:-0}" -gt 83 ]; then hot=$((hot+1)); else hot=0; fi
    b20=0; b40=0; case "$R" in 0x*) [ $(( R & 0x20 )) -ne 0 ] && b20=1; [ $(( R & 0x40 )) -ne 0 ] && b40=1;; esac
    if [ $b20 = 1 ] || [ $b40 = 1 ]; then cont=$((cont+1)); else cont=0; fi
    if [ ! -e "$GSTOPF" ]; then
      [ $b40 = 1 ] && echo "0x40 (HW thermal slowdown) at $(date +%H:%M)" > "$GSTOPF"
      [ $hot -ge 10 ] && echo "the core above 83 C for 10 minutes at $(date +%H:%M)" > "$GSTOPF"
      [ -e "$GSTOPF" ] && { echo "$line" >> "$GPULOG"; log "GPU stop: $(cat "$GSTOPF"): $line"; }
    fi
    [ ! -e "$ONEF" ] && [ $cont -gt 30 ] && { echo "$(date +%H:%M)" > "$ONEF"; log "GPU: 0x20/0x40 for 30 minutes in a row: no new future from now"; }
    n=$((n+1)); sleep 60
  done; }

# --- 1. the engine and the two mornings (archived at 00:04: main, shadow's "Day 54 begins" and "Day 60 begins")
log "armed (pid $$)"; rm -f "$DONEF" "$STOPF" "$GSTOPF" "$ONEF" "$STARTF" "$POSTF" "$SP"/talk-finish-*.json; touch "$DONEF" "$STARTF"
ECOMMIT=$(cd "$REPO" && git rev-parse --short=8 github/main)
(cd "$REPO" && git grep -q HEGEL_TALK_SCENE github/main -- world/config.py) || blocked "main ($ECOMMIT) does not hold HEGEL_TALK_SCENE. Nothing ran."
for f in talk-engine.tar talk-morning-54.tar talk-morning-60.tar; do [ -s "$SP/$f" ] || blocked "$f is missing. Nothing ran."; done
log "engine: main $ECOMMIT; mornings: Day 54 shadow ${M54:0:8}, Day 60 shadow ${M60:0:8}"
SET=$(W python3 $WSP/talk_setup.py $ECOMMIT $MODEL_SHA 54:$M54:2026-11-24:2026-11-23 60:$M60:2026-11-30:2026-11-29 2>&1); log "setup: $(echo "$SET" | tr '\n' ' ' | cut -c1-700)"
echo "$SET" | grep -q '"pin_matches": true' || blocked "the setup did not finish, or 8082 is not the pinned server: \`$(echo "$SET" | tail -2 | tr '\n' ' ' | cut -c1-300)\`. Nothing ran."
check8082 "before the night"; [ $? = 1 ] && blocked "8082 does not answer, even after the Windows starter. Nothing ran."
if [ ! -d "$BR" ]; then (cd "$REPO" && git worktree add -q -b $BRANCH "$(cygpath -m "$BR")" github/main) || blocked "the branch worktree failed. Nothing ran."; fi
mkdir -p "$BR/$DEST"
gpu_logger & GPUPID=$!; trap 'kill $GPUPID 2>/dev/null' EXIT
T0=$(date +%H:%M)

# --- 2. the futures: the queue, three at once
qi=0
declare -A AT730 FIN
while :; do
  H=$(hhmm); late=no; { morning_side && [ $H -ge 700 ]; } && late=yes
  while [ $qi -lt ${#QUEUE[@]} ] && [ $(nrunning) -lt $MAXRUN ] && [ $late = no ] && [ ! -e "$GSTOPF" ] && [ ! -e "$ONEF" ]; do
    f=${QUEUE[$qi]}; qi=$((qi+1)); start_future ${f%-*} ${f#*-}
  done
  for f in "${QUEUE[@]}"; do
    a=${f%-*}; s=${f#*-}; running $a $s || continue
    [ -e "$GSTOPF" ] && stop_future $a $s "the GPU rule ($(cat "$GSTOPF"))"
    if morning_side && [ $H -ge 730 ]; then
      n=$(ndays $a $s)
      if [ -z "${AT730[$f]}" ]; then AT730[$f]=$n; log "07:30: $f has $n day files; no new day from now"
      elif [ "${n:-0}" -gt "${AT730[$f]}" ]; then stop_future $a $s "07:30: a new day began after 07:30"; fi
    fi
    morning_side && [ $H -ge 745 ] && stop_future $a $s "07:45"
  done
  for f in "${QUEUE[@]}"; do
    a=${f%-*}; s=${f#*-}
    if started $a $s && ! running $a $s && [ -z "${FIN[$f]}" ]; then
      FIN[$f]=1; log "$f ended: $(grep "^$f " "$DONEF")"; finish_one $a $s; commit_push "$a $s"
    fi
  done
  [ $(nrunning) = 0 ] && { [ $qi -ge ${#QUEUE[@]} ] || [ $late = yes ] || [ -e "$GSTOPF" ] || [ -e "$ONEF" ]; } && break
  if [ $(( $(date +%s) - ${LASTCHK:-0} )) -ge 600 ]; then
    LASTCHK=$(date +%s)
    if ! up; then check8082 "during the night"; [ $? = 1 ] && for f in "${QUEUE[@]}"; do stop_future ${f%-*} ${f#*-} "8082 stopped answering"; done; fi
    pr=""; for f in "${QUEUE[@]}"; do running ${f%-*} ${f#*-} && pr="$pr${pr:+, }$f"; done
    log "progress: $(wc -l < "$DONEF") of ${#QUEUE[@]} ended; running: ${pr:-nothing}"
  fi
  sleep 30
done

# --- 3. the end
kill $GPUPID 2>/dev/null
sleep 30; check8082 "after the night"; c=$?
LIVE="8082 answers after the night."
[ $c = 2 ] && LIVE="**8082 had stopped answering; the Windows starter brought it back.**"
[ $c = 1 ] && LIVE="**8082 does not answer after the night: it needs a human before 08:59.**"
commit_push "the end"
TMAX=$(awk -F', ' 'NR>1{if($2+0>m)m=$2+0} END{print m}' "$GPULOG" 2>/dev/null)
HEAD=$(cd "$BR" && git rev-parse --short HEAD); STOPS=$(tr '\n' ';' < "$STOPF" 2>/dev/null)
GR=""; [ -e "$GSTOPF" ] && GR=" **GPU rule:** $(cat "$GSTOPF")."; [ -e "$ONEF" ] && GR="$GR No new future after $(cat "$ONEF") (0x20/0x40 for 30 minutes in a row)."
NOTRUN=""; [ $qi -lt ${#QUEUE[@]} ] && NOTRUN=" Not started: ${QUEUE[*]:$qi}."
printf '%s\n' "**DONE, the HEGEL_TALK_SCENE rehearsal (PC seat, $(date +%H:%M) Berlin), unread, on \`$BRANCH\` (\`$HEAD\`):** \`pc/TALK-SCENE.md\` \"Before it goes on\", on Welt's \"go\" of 29 November: one-day runs, the switch off and on, from Day 54's saved morning (shadow \`${M54:0:8}\`: Guru Nanak Jayanti, his talk at the IIC at 18:30) and Day 60's (shadow \`${M60:0:8}\`: no holiday, no talk); seeds ${SEEDS[*]} (the PC seat's choice: the file names none); main \`$ECOMMIT\`, every other switch as the Pi runs; $T0 to $(date +%H:%M). **$(days_line).** How each stopped: ${STOPS:-all ran to their end}.$NOTRUN$GR GPU max ${TMAX} °C. Layout: \`$DEST/{off54,on54,off60,on60}/futures/<seed>/\` with \`days/\`, \`health.jsonl\`, \`RUN.json\`, \`log\`, \`slots.txt\`, \`calls.jsonl\`; \`gpu-log.csv\`. Live server never restarted. $LIVE" > "$POSTF"
log "done"
