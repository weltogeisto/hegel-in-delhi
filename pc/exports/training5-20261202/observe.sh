#!/bin/bash
# The latency observation tools/recorded_llama.LatencyGuard reads (observed_unix, latency_s, limit_s): every minute, his last natural
# step's mind time as the Pi's own status reports it. Our spare-slot calls stop when his step took longer than LIMIT seconds.
# Runs as user ai until the file STOP-OBSERVER exists or day.sh ends.
W=/home/ai/w28; OUT=$W/latency.json; LIMIT=180; PARENT=$1
while [ -d /proc/$PARENT ] && [ ! -e $W/STOP-OBSERVER ]; do      # /proc, not kill -0: the parent is root's
  line=$(/mnt/c/Windows/System32/OpenSSH/ssh.exe -i C:/Users/hendr/.ssh/gondolin_key -o BatchMode=yes -o ConnectTimeout=15 faqts@gondolin \
         'cd ~/hegel-in-delhi && python3 -m world status 2>/dev/null | grep -E "^last step"' 2>/dev/null | tr -d '\r')
  lat=$(echo "$line" | grep -oE '\((mind|away|bedtime|[a-z]+), [0-9.]+s' | grep -oE '[0-9.]+' | tail -1)
  if [ -n "$lat" ]; then
    printf '{"observed_unix": %s, "latency_s": %s, "limit_s": %s, "line": "%s"}\n' "$(date +%s)" "$lat" "$LIMIT" "$(echo "$line" | tr -d '"' | cut -c1-120)" > $OUT.tmp && mv $OUT.tmp $OUT
  fi
  sleep 60
done
