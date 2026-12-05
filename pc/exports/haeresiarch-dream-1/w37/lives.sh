#!/bin/bash
# W35 (W38, "if the lives did not run in the night"): the trunk commands of t7101 and d7102 from room/PLAN.md, as they stand, side by side,
# from the checkout's root at 48eb80c3, plain Qwen on 8082 as live. Until their thirtieth day (--days 30) or 07:30 Berlin. Then the count.
# Run as user ai. Log /home/ai/w38/lives.log; the end is marked by /home/ai/w38/LIVES-ENDED.
set -u
W=/home/ai/w38; SRC=$W/src; LOG=$W/lives.log; R=pc/exports/haeresiarch-dream-1/room
export TZ=Europe/Berlin
log() { echo "[$(date +%FT%T)] $*" >> $LOG; }
cd $SRC
cmd() { grep -E "^\| $1 \|" $R/PLAN.md | sed -E 's/.*`(python3 -m haeresiarch\.worlds\.hegel_delhi run [^`]*)`.*/\1/'; }
C1=$(cmd t7101); C2=$(cmd d7102)
[ -n "$C1" ] && [ -n "$C2" ] || { log "the two trunk commands not found in PLAN.md"; touch $W/LIVES-ENDED; exit 1; }
echo "$C1" > $W/cmd-t7101.txt; echo "$C2" > $W/cmd-d7102.txt
now=$(date +%s); t=$(date -d "07:30" +%s); [ $t -le $now ] && t=$(date -d "tomorrow 07:30" +%s); limit=$((t-now))
log "lives begin at $(date +%H:%M); main $(git rev-parse --short HEAD); at most $((limit/60)) minutes"
timeout --signal=TERM $limit bash -c "$C1" > $W/t7101.out 2>&1 & p1=$!
timeout --signal=TERM $limit bash -c "$C2" > $W/d7102.out 2>&1 & p2=$!
wait $p1; r1=$?; log "t7101 ended rc=$r1"
wait $p2; r2=$?; log "d7102 ended rc=$r2"
n1=$(python3 -c "import sys; from haeresiarch.worlds import hegel_delhi as h; print(len(h.read_life(sys.argv[1])))" $R/lives/t7101 2>>$LOG)
n2=$(python3 -c "import sys; from haeresiarch.worlds import hegel_delhi as h; print(len(h.read_life(sys.argv[1])))" $R/lives/d7102 2>>$LOG)
N=$(( n1 < n2 ? n1 : n2 ))
echo "{\"t7101\": $n1, \"d7102\": $n2, \"N\": $N, \"rc\": [$r1, $r2], \"head\": \"$(git rev-parse HEAD)\", \"ended\": \"$(date +%FT%T)\"}" > $W/LIVES.json
log "lived days: t7101 $n1, d7102 $n2, N $N"
touch $W/LIVES-ENDED
