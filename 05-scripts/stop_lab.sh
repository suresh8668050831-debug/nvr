#!/bin/bash
# Stop the native VisionGuard lab stack.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
for name in "python -m frigat[e]" "nginx_stu[b].py" "sbin/mosquitt[o]"; do
    pkill -f "$name" && echo "stopped: $name"
done
