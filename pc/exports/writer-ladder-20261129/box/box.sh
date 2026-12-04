#!/bin/bash
# The sealed box (pc/LOCAL-MIND.md, Security 6; pc/WRITER-LADDER.md). Run as root in WSL:
#   box.sh NAME MODELDIR -- inside.sh's arguments
# Inside: its own network (loopback only, no route out), its own mounts (no Windows drive, no home, no interop socket,
# /init replaced), its own pids. Everything inside runs as nobody (65534) with no capability and no_new_privs.
# It sees: the newest llama.cpp build and its CUDA runtime (read-only), ONE model folder (read-only), the requests and the
# runner (read-only), and one folder for replies. Nothing else of ours.
set -euo pipefail
NAME=$1; MODELDIR=$2; shift 2; [ "${1:-}" = "--" ] && shift
L=/home/ai/ladder; OUT=$L/out/$NAME
[ "$(id -u)" = 0 ] || { echo "box: run as root"; exit 2; }
[ -d "$MODELDIR" ] || { echo "box: no model folder $MODELDIR"; exit 2; }
mkdir -p "$OUT" /box/llama /box/cudart /box/model /box/req /box/out
chown 65534:65534 "$OUT"
exec unshare --net --mount --pid --ipc --uts --fork --kill-child --mount-proc -- /bin/bash "$L/box-inner.sh" "$MODELDIR" "$OUT" "$@"
