#!/bin/bash
# Training 5's reading by Neon (pc/TRAINING-5.md "Neon reads after"; Welt 10 Dec: "you work together with antigravity").
# Six folders r1..r6 built by build_packet.py from main c51ae100 (no keys). One fresh Antigravity conversation per folder (model "pro").
# The one who starts them reads neither texts nor answers. Log: t5-neon.log ; conversations: conversations.txt
set -u
E=/c/Users/hendr/hegel-eval/t5-neon; LOG=$E/t5-neon.log
LS=/c/Users/hendr/AppData/Local/Programs/antigravity/resources/bin/language_server.exe
PY=/c/Users/hendr/AppData/Local/Programs/Python/Python312/python.exe
log() { echo "[$(date +%FT%T)] $*" >> $LOG; }
auth() { local f; f=$(ls -t ~/.gemini/antigravity/daemon/*.json | head -1)
  export ANTIGRAVITY_LS_ADDRESS=127.0.0.1:$("$PY" -c "import json;print(json.load(open(r'$(cygpath -w $f)'))['httpPort'])")
  export ANTIGRAVITY_CSRF_TOKEN=$("$PY" -c "import json;print(json.load(open(r'$(cygpath -w $f)'))['csrfToken'])"); }
run() {  # N TRY
  local n=$1 d=$E/run/r$1-t$2 cid chk w s0 s1 st
  rm -rf $d; mkdir -p $d; cp $E/packet/r$n/* $d/
  auth; w=$(cygpath -w $d)
  cid=$("$LS" agentapi new-conversation --model=pro "--title=Training 5 r$n (blind read)" "Your folder is $w. Work only inside it: every file named below is in that folder, and the check is run there (python3 check.py r$n, or with the full path of python if python3 is not found).

$(cat $d/PROMPT.md)" 2>&1 | "$PY" -c "import sys,json;d=json.load(sys.stdin);print(d.get('response',{}).get('newConversation',{}).get('conversationId') or ('ERR '+str(d.get('error'))[:200]))")
  log "r$n: conversation $cid (try $2)"; echo "r$n t$2 $cid" >> $E/conversations.txt
  st=0; s0=; for i in $(seq 1 400); do s1=$(stat -c %s $d/r$n.out.jsonl 2>/dev/null); if [ -n "$s1" ] && [ "$s1" = "$s0" ]; then st=$((st+1)); else st=0; fi; s0=$s1; [ $st -ge 15 ] && (cd $d && "$PY" check.py r$n 2>&1 | grep -q "ALL OK") && break; [ $st -ge 40 ] && break; sleep 6; done
  chk=$(cd $d && "$PY" check.py r$n 2>&1 | tail -1 | tr -d '\r')
  log "r$n: check: $chk"
  if [ "$chk" = "ALL OK" ]; then mkdir -p $E/ballots; cp $d/r$n.out.jsonl $E/ballots/neon-r$n.jsonl; return 0; fi
  return 1
}
log "start"
for n in 1 2 3 4 5 6; do run $n 1 || run $n 2 || log "r$n: no ballot after two tries"; done
log "done: $(ls $E/ballots 2>/dev/null | tr '\n' ' ')"
