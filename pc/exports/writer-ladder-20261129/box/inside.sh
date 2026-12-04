#!/bin/bash
# As nobody, inside the box:  inside.sh MODELFILE NGL CTX NP NAME ALIAS TEMPLATE REQUESTS...   ("-" for none)
# The checks first; a box that is not sealed starts nothing. Then the trial server on 127.0.0.1:18802 and one runner a requests file.
set -u
MODELFILE=$1; NGL=$2; CTX=$3; NP=$4; NAME=$5; ALIAS=$6; TPL=$7; shift 7
O=/box/out; PORT=18802
if ! python3 /box/req/checks.py > $O/checks.out 2>&1; then
  echo "BOX NOT SEALED: nothing started"
  python3 -c "import json;[print('  FAILS:',k) for k,x in json.load(open('$O/BOX-CHECKS.json'))['verdict'].items() if not x]" 2>/dev/null || tail -5 $O/checks.out
  exit 3
fi
echo "box sealed: all $(python3 -c "import json;print(len(json.load(open('$O/BOX-CHECKS.json'))['verdict']))") checks hold"
[ "$MODELFILE" = "-" ] && exit 0
[ -r "/box/model/$MODELFILE" ] || { echo "no model /box/model/$MODELFILE"; exit 4; }
if [ "$NGL" = "meta" ]; then python3 /box/req/ggufmeta.py "/box/model/$MODELFILE" "$O/$NAME"; exit $?; fi
args=(-m "/box/model/$MODELFILE" -ngl "$NGL" -c "$CTX" -np "$NP" --host 127.0.0.1 --port $PORT --alias "$ALIAS")
[ "$TPL" != "-" ] && args+=(--jinja --chat-template-file "/box/req/$TPL")
printf '%s\0' /box/llama/llama-server "${args[@]}" | sha256sum | cut -d' ' -f1 > $O/argv-$NAME.sha256
printf '%s\n' /box/llama/llama-server "${args[@]}" > $O/argv-$NAME.txt
/box/llama/llama-server "${args[@]}" > $O/server-$NAME.log 2>&1 &
SRV=$!
code=000
for i in $(seq 1 240); do
  code=$(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:$PORT/health)
  [ "$code" = 200 ] && break
  kill -0 $SRV 2>/dev/null || break
  sleep 5
done
if [ "$code" != 200 ]; then echo "server not healthy ($code)"; tail -12 $O/server-$NAME.log; kill $SRV 2>/dev/null; exit 5; fi
echo "healthy $(date +%T); gpu $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
curl -s http://127.0.0.1:$PORT/props | python3 -c 'import sys,json; d=json.load(sys.stdin); print(json.dumps({"build_info": d.get("build_info"), "total_slots": d.get("total_slots"), "model_alias": d.get("model_alias"), "n_ctx": (d.get("default_generation_settings") or {}).get("n_ctx"), "chat_template_chars": len(d.get("chat_template") or "")}))' > $O/PROPS-$NAME.json
cat $O/PROPS-$NAME.json
rc=0; n=0; pids=()
for REQ in "$@"; do
  stem=$(basename "$REQ" .jsonl); stem=${stem#REQUESTS-}
  ( cd /box/req/repo && python3 tools/run_requests.py --requests "/box/req/$REQ" --server http://127.0.0.1:$PORT --job "$O/job-$stem" --out "$O/REPLIES-$stem.jsonl" --night --slot $n --timeout 900 > "$O/runner-$stem.out" 2>&1 ) &
  pids+=($!); n=$((n+1))
done
for p in "${pids[@]}"; do wait $p || rc=1; done
echo "gpu at the end $(nvidia-smi --query-gpu=memory.used,temperature.gpu --format=csv,noheader)"
kill $SRV 2>/dev/null; wait $SRV 2>/dev/null
for REQ in "$@"; do
  stem=$(basename "$REQ" .jsonl); stem=${stem#REQUESTS-}
  echo "ledger $stem: $(python3 -c "import json;d=json.load(open('$O/job-$stem/LEDGER.json'));print({k:d[k] for k in ('requests','replied','failed','stopped','complete')})" 2>&1)"
done
exit $rc
