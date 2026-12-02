#!/bin/bash
# Root inside the new namespaces: mount what the box may see, hide the rest, drop every privilege, start inside.sh.
set -euo pipefail
MODELDIR=$1; OUT=$2; shift 2
NB=b12816; R=/home/ai/local-ai/llama/release-$NB
ip link set lo up
mount -t sysfs -o ro,nosuid,nodev,noexec sysfs /sys     # this namespace's own view: /sys/class/net holds only lo
ro() { mount --bind "$1" "$2"; mount -o remount,bind,ro,nosuid,nodev "$2"; }
ro "$R/llama-$NB" /box/llama
ro "$R/cudart-llama-$NB-bin-ubuntu-cuda-12.8-x64/cudart-llama-$NB-bin-ubuntu-cuda-12.8-x64" /box/cudart
ro "$MODELDIR" /box/model
ro /home/ai/ladder/req /box/req
mount --bind "$OUT" /box/out; mount -o remount,bind,nosuid,nodev,noexec /box/out
for d in /mnt /home /root /run/WSL /run/user /media /srv /opt; do
  if [ -d "$d" ]; then mount -t tmpfs -o size=64k,mode=555,nosuid,nodev,noexec tmpfs "$d"; fi
done
mount -t tmpfs -o size=512m,mode=1777,nosuid,nodev,noexec tmpfs /tmp
mount -t tmpfs -o size=64m,mode=1777,nosuid,nodev,noexec tmpfs /dev/shm
mount -t tmpfs -o size=64k,mode=1777,nosuid,nodev,noexec tmpfs /var/tmp
mount --bind /usr/bin/false /init            # WSL's interop starts a Windows .exe through /init: not from in here
hostname box
exec setpriv --reuid=65534 --regid=65534 --clear-groups --no-new-privs --bounding-set=-all --inh-caps=-all --ambient-caps=-all -- \
  /usr/bin/env -i PATH=/usr/lib/wsl/lib:/usr/sbin:/usr/bin:/sbin:/bin HOME=/box/out TMPDIR=/tmp LANG=C.UTF-8 \
  LD_LIBRARY_PATH=/box/llama:/box/cudart /bin/bash /box/req/inside.sh "$@"
