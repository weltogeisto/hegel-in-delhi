#!/bin/bash
# W24, the day's part: the four candidate files, each into its own folder, each checked against the repository's own sha256 (the API's lfs.oid).
# Welt's yes: DECISIONS 74 (29 November) and "you have the go" (2 December, 11:00 Berlin). Nothing here opens a file.
M=/c/AI/models; L="$(dirname "$0")/fetch.log"; R="$(dirname "$0")/FETCH.jsonl"
log() { echo "[$(date +%FT%T)] $*" | tee -a "$L"; }
one() { # arm repo file dir
  local arm=$1 repo=$2 file=$3 dir=$M/$4 api meta size oid got gsize
  mkdir -p "$dir"
  meta=$(curl -fsS --retry 5 "https://huggingface.co/api/models/$repo/tree/main" | python -c "
import json,sys
for e in json.load(sys.stdin):
    if e.get('path')==sys.argv[1]: print(e['size'], e['lfs']['oid'])" "$file")
  size=${meta% *}; oid=${meta#* }
  [ -n "$oid" ] && [ "$size" != "$oid" ] || { log "$arm: no size/sha256 from the repository's listing: STOP"; return 1; }
  log "$arm: $repo / $file, $size bytes, sha256 $oid -> $dir"
  curl -fL --retry 20 --retry-delay 10 -C - -sS -o "$dir/$file" "https://huggingface.co/$repo/resolve/main/$file" 2>>"$dir/download.err" || { log "$arm: download FAILED (see $dir/download.err)"; return 1; }
  gsize=$(stat -c %s "$dir/$file"); got=$(sha256sum "$dir/$file" | cut -d' ' -f1)
  echo "$got  $file" > "$dir/$file.sha256"
  if [ "$got" = "$oid" ] && [ "$gsize" = "$size" ]; then ok=true; log "$arm: hash and size MATCH"; else ok=false; log "$arm: MISMATCH got $gsize bytes sha256 $got"; fi
  printf '{"arm":"%s","repo":"%s","file":"%s","bytes":%s,"sha256":"%s","repo_sha256":"%s","match":%s,"at":"%s","path":"%s"}\n' "$arm" "$repo" "$file" "$gsize" "$got" "$oid" "$ok" "$(date +%FT%T)" "$dir/$file" >> "$R"
}
log "start; free on C: $(df -BG --output=avail /c | tail -1 | tr -d ' ')"
one QN unsloth/Qwen3.8-27B-GGUF Qwen3.8-27B-UD-Q4_K_M.gguf Qwen3.8-27B-UD31
one G4 google/gemma-4-31B-it-qat-q4_0-gguf gemma-4-31B_q4_0-it.gguf Gemma-4-31B
one MG meta-models/Muse-Glimmer-30B-GGUF Muse-Glimmer-30B-KQuant-17GB-Q4_K_M.gguf Muse-Glimmer-30B
one HM bartowski/Altworld_Hemmingway-1-GGUF Altworld_Hemmingway-1-Q4_K_M.gguf Hemmingway-1
log "end; free on C: $(df -BG --output=avail /c | tail -1 | tr -d ' ')"
