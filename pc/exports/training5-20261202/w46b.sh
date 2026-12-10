#!/bin/bash
# W46, second part (pc/TASKS.md W46, cloud 10 Dec): REQUESTS-translate-adapter-reformbill.jsonl, 106 calls, run exactly as the P0
# translation: plain Qwen on 8082 as live, slot 1, latency guard 180 s, inference only, stop by 20:30 Berlin.
# Waits until main carries the file with sha256 ab81fe87…, clones main fresh, runs, pushes to codex/day-jobs-20261202, posts on PR #1.
# Replies unread. Run as root. Working folder /home/ai/w46/b, log /home/ai/w46/w46b.log
set -u
B=/home/ai/w46/b; SRC=$B/src; LOG=/home/ai/w46/w46b.log; F=pc/exports/training5-20261202; N=translate-adapter-reformbill
WT=/mnt/c/AI/projects/hegel-wt-dayjobs; SHA=ab81fe87
RAW=https://raw.githubusercontent.com/weltogeisto/hegel-in-delhi/main/$F/REQUESTS-$N.jsonl
GIT="/mnt/c/Program Files/Git/cmd/git.exe"; GH="/mnt/c/Program Files/GitHub CLI/gh.exe"
export TZ=Europe/Berlin
log() { echo "[$(date +%FT%T)] $*" >> $LOG; }
post() { local f=/mnt/c/Users/hendr/AppData/Local/Temp/w46b-post.md; { cat; echo; echo "---"; echo "🤖 Generated with [Claude Code](https://claude.com/claude-code)"; } > $f
         "$GH" pr comment 1 --repo weltogeisto/hegel-in-delhi --body-file 'C:\Users\hendr\AppData\Local\Temp\w46b-post.md' >> $LOG 2>&1; }
ledger() { python3 -c "import json;d=json.load(open('$B/job-tr/LEDGER.json'));print(d.get('replied'),'of',d.get('requests'),'failed',len(d.get('failed') or []), (d.get('stopped') or '')[:90])" 2>&1; }
mkdir -p $B && chown ai:ai $B
mkdir $B/lock 2>/dev/null || { log "lock exists: another waiter; nothing done"; exit 0; }
log "waiter started (pid $$); waiting for main to carry REQUESTS-$N.jsonl $SHA…"
END=$(date -d "$(date +%F) 20:30" +%s); GIVEUP=$(date -d "$(date +%F) 20:00" +%s); seen="not on main"
# --- wait for main
while :; do
  h=$(curl -s -f -m 30 -H 'Cache-Control: no-cache' "$RAW?t=$(date +%s)" | sha256sum | cut -c1-8)
  if curl -s -f -o /dev/null -m 30 "$RAW?t=$(date +%s)"; then seen="on main as $h…"; else seen="not on main"; fi
  [ "$h" = $SHA ] && break
  [ $(date +%s) -ge $GIVEUP ] && { log "gave up at 20:00: $seen"; printf '%s\n' "**BLOCKED, W46's second part (PC seat, $(date +%H:%M) Berlin):** by 20:00 main did not carry \`$F/REQUESTS-$N.jsonl\` with sha256 \`$SHA…\` ($seen). Nothing run." | post; exit 1; }
  sleep 120
done
log "main carries it ($h)"
rm -rf $SRC; su ai -s /bin/bash -c "git clone -q https://github.com/weltogeisto/hegel-in-delhi.git $SRC"
MAIN=$(cd $SRC && git rev-parse --short HEAD); REQ=$SRC/$F/REQUESTS-$N.jsonl
h=$(sha256sum $REQ 2>/dev/null | cut -c1-8); log "checkout $MAIN; requests $h; $(wc -l < $REQ 2>/dev/null) lines; stop by 20:30"
[ "$h" = $SHA ] || { printf '%s\n' "**BLOCKED, W46's second part (PC seat, $(date +%H:%M)):** the fresh clone of main \`$MAIN\` has \`REQUESTS-$N.jsonl\` as \`$h…\`, not \`$SHA…\`. Nothing run." | post; exit 1; }
[ "$(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:8082/health)" = 200 ] || { printf '%s\n' "**BLOCKED, W46's second part (PC seat, $(date +%H:%M)):** 8082 does not answer. Nothing run." | post; exit 1; }
# --- the latency observer (as W46's first part)
sed "s|^W=/home/ai/w46;|W=$B;|" /home/ai/w46/observe.sh > $B/observe.sh; chown ai:ai $B/observe.sh; rm -f $B/STOP-OBSERVER $B/latency.json
su ai -s /bin/bash -c "bash $B/observe.sh $$" &
for i in $(seq 1 30); do [ -s $B/latency.json ] && break; sleep 3; done
log "start; latency $(cat $B/latency.json 2>/dev/null)"
for k in $(seq 1 80); do
  left=$(( END - $(date +%s) )); [ $left -gt 60 ] || { log "20:30 reached"; break; }
  timeout $left su ai -s /bin/bash -c "cd $SRC && python3 tools/run_requests.py --requests $REQ --server http://127.0.0.1:8082 --job $B/job-tr --out $B/REPLIES-$N.jsonl --slot 1 --timeout 900 --latency-observation $B/latency.json" >> $B/tr.out 2>&1
  log "pass $k: $(ledger)"
  [ -s $B/REPLIES-$N.jsonl ] && break
  sleep 120
done
touch $B/STOP-OBSERVER
lg=$(ledger); log "tr: $lg"
# --- push and post
( cd $WT && "$GIT" fetch -q github && "$GIT" merge -q --ff-only github/codex/day-jobs-20261202 >/dev/null 2>&1 )
[ -s $B/REPLIES-$N.jsonl ] && cp $B/REPLIES-$N.jsonl $WT/$F/
cp $B/job-tr/LEDGER.json $WT/$F/LEDGER-$N.json 2>/dev/null; cp $LOG $WT/$F/w46b-log.txt; cp /home/ai/w46/w46b.sh $WT/$F/
if [ -s $B/REPLIES-$N.jsonl ]; then what="complete"; else what="stopped at 20:30, the rest tomorrow by day in the same job"; fi
H=$(cd $WT && "$GIT" add -A pc/exports && "$GIT" -c user.name="Claude on the PC" -c user.email=noreply@anthropic.com commit -q -m "W46, second part: the adapter's Reform Bill letters translated, $what (unread)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" >/dev/null 2>&1; "$GIT" push -q github HEAD:codex/day-jobs-20261202 >/dev/null 2>&1; "$GIT" rev-parse --short HEAD | tr -d '\r')
printf '%s\n' "**DONE, W46's second part, \`REQUESTS-$N.jsonl\`, $what (PC seat, $(date +%H:%M) Berlin), unread, \`codex/day-jobs-20261202\` (\`$H\`):** \`$SHA…\` (106) on plain Qwen, 8082 slot 1, as the P0 translation (latency guard 180 s), from main \`$MAIN\`: $lg. Replies as \`REPLIES-$N.jsonl\`, ledger as \`LEDGER-$N.json\`. Hegel lives meanwhile on the same server; nothing reached his world." | post
log "posted"
