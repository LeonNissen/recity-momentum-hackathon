#!/bin/bash
# Records the clips that are not recorded yet, logging to progress/log.txt. Usage: record_all.sh [demo1 demo2 ...]
# Uses the project-local recorder (progress/record_web.mjs), patched to wait for
# domcontentloaded instead of networkidle2: the twin app fires thousands of tile
# requests after load, so networkidle2 is a race that often times out.
# HV_REALTIME=1 records in real time via CDP screencast: the default frame-by-frame
# mode patches the page's clocks 10x slow, which stalls MapLibre's tile/render
# scheduling so the app never finishes initializing.
cd "$(dirname "$0")/../.." || exit 1
export HV_REALTIME=1
DEPS="$HOME/.cache/demoreel"
LOG=pangeai-video/progress/log.txt
URL=${URL:-http://localhost:5280/}
NAMES=${*:-demo1 demo2 demo3 demo4 demo5}
for n in $NAMES; do
  if [ -f "pangeai-video/rec/$n.mp4" ]; then echo "$(date +%H:%M:%S) $n already recorded, skipped" >> "$LOG"; continue; fi
  echo "$(date +%H:%M:%S) $n: recording" >> "$LOG"
  out=$(node pangeai-video/progress/record_web.mjs "$DEPS" "$URL" "$PWD/pangeai-video/rec/$n.steps.json" "$PWD/pangeai-video/rec/$n.mp4" 1600 900 2>&1)
  echo "$out" | grep -E "step failed|Error|error|\"out\"" | sed "s/^/$(date +%H:%M:%S) $n: /" >> "$LOG"
  [ -f "pangeai-video/rec/$n.mp4" ] && echo "$(date +%H:%M:%S) $n: done" >> "$LOG" || echo "$(date +%H:%M:%S) $n: FAILED" >> "$LOG"
done
echo "$(date +%H:%M:%S) all recordings finished" >> "$LOG"
