#!/usr/bin/env bash
# Render every stale narration, one article at a time, each in a fresh process that
# may use 8 GB and no swap. The machine also runs the cluster's VMs: never run two of
# these, and stop at the first failure.   audio/render_all.sh [how many]
set -euo pipefail
cd "$(dirname "$0")"
exec 9>/tmp/substrate-narration.lock
flock -n 9 || { echo "already running"; exit 1; }
py=${NARRATION_PYTHON:-$(poetry env info -e)}
"$py" render.py --check | sed -n 's/^audio: stale or never rendered: \([^ ]*\).*/\1/p' | head -n "${1:-999}" > /tmp/substrate-narration.todo || true
while read -r key; do
  free_gb=$(awk '/MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo)
  (( free_gb >= 14 )) || { echo "only ${free_gb} GB free, stopping before $key"; exit 1; }
  systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 nice -n 19 "$py" render.py --no-upload --jobs 1 "$key" < /dev/null
done < /tmp/substrate-narration.todo
echo "done"
