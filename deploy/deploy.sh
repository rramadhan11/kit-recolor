#!/usr/bin/env bash
# Ships both pages to the VPS, builds the image there, and restarts the site.
# Run on your machine:
#
#   deploy/deploy.sh
set -euo pipefail

HOST=${KIT_RECOLOR_HOST:-sumoagent}              # ssh config alias
DIR=${KIT_RECOLOR_DIR:-projects/kit-recolor}     # relative to the remote home
URL=${KIT_RECOLOR_URL:-https://kit-recolor.gemps.my.id}

# A dropped connection fails within a minute instead of hanging.
ssh() { command ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=4 "$@"; }

cd "$(dirname "$0")/.."
for test in recolor.test.js atlas.test.mjs poses.test.mjs; do node "$test"; done

echo "shipping to $HOST:$DIR"
# Only what the site needs: not the Wing Zero model or the Blender files. COPYFILE_DISABLE keeps
# macOS tar from adding ._ metadata files.
COPYFILE_DISABLE=1 tar -cf - paint.html index.html style.css recolor.js logo.svg logo.png robot-plain.webp robot-painted.webp atlas.mjs paint3d.mjs poses.mjs scenes.mjs \
  badak_robot.glb badak_ksatria.glb owl_robot.glb deploy |
  ssh "$HOST" "mkdir -p '$DIR' && tar -x -C '$DIR' --warning=no-unknown-keyword"

ssh "$HOST" "cd '$DIR/deploy' && docker compose up -d --build"

for _ in $(seq 1 30); do
  if curl -fsS -o /dev/null "$URL/"; then
    echo "up: $URL"
    exit 0
  fi
  sleep 2
done
echo "deployed, but $URL does not answer yet (check: ssh $HOST 'cd $DIR/deploy && docker compose logs')" >&2
exit 1
