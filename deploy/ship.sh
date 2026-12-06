#!/bin/sh
# Ship Autocity, built here, to a Docker machine (#i174, docs/deploy.md). Run from the checkout after `make twin-data`:
#
#   deploy/ship.sh you@studio.local            # into ~/autocity on that machine (needs Remote Login there)
#   deploy/ship.sh you@studio.local:autocity   # same, folder named explicitly
#   deploy/ship.sh /Volumes/Stick/autocity     # a local folder, e.g. a disk you carry over
#
# Builds the image, then copies into the folder: the image (autocity-image.tar.gz, about 2 GB), compose.yaml,
# deploy/Caddyfile, data/ (files tracked in git only: local Autocity runs stay here) and twin/public/data (Seattle's
# fine-tuned 3D model included, without its two source models: the viewer streams the *-browser.glb files).
# Safe to run again: only changed data is sent, and files that runs on the target added are kept. .env is never sent.
set -eu
target=${1:?usage: deploy/ship.sh you@host[:folder] | /local/folder}
cd "$(git rev-parse --show-toplevel)"
test -f twin/public/data/cities.json || { echo "twin/public/data is empty: run make twin-data first" >&2; exit 1; }

case $target in
  /*|./*|../*) host=""; dir=$target ;;
  *:*) host=${target%%:*}; dir=${target#*:} ;;
  *) host=$target; dir=autocity ;;
esac
dest=${host:+$host:}$dir
run() { if [ -n "$host" ]; then ssh "$host" "$1"; else sh -c "$1"; fi; }

echo "1/4 building the image"
docker build -q -t autocity:latest . >/dev/null

echo "2/4 folders and config -> $dest"
run "mkdir -p '$dir/deploy' '$dir/data' '$dir/twin/public/data' '$dir/runs' '$dir/claude-state'"
rsync -a compose.yaml "$dest/compose.yaml"
rsync -a deploy/Caddyfile "$dest/deploy/Caddyfile"

echo "3/4 data/ (tracked files) and twin/public/data -> $dest"
(cd data && git ls-files -z .) | rsync -a --from0 --files-from=- data/ "$dest/data/"
# Cities registered by local Autocity runs (untracked in data/autocity) are not part of the deployment.
local_cities=""
for f in $(git ls-files --others --exclude-standard data/autocity | grep -E '^data/autocity/[^/]+[.]json$'); do
  local_cities="$local_cities --exclude=/$(basename "$f" .json)/"
done
# shellcheck disable=SC2086
rsync -a --exclude=/seattle/seattle-2080.glb --exclude=/seattle/seattle-today-delta.glb $local_cities \
  twin/public/data/ "$dest/twin/public/data/"

echo "4/4 image -> $dest/autocity-image.tar.gz"
docker save autocity:latest | gzip -1 | run "cat > '$dir/autocity-image.tar.gz'"

echo "Done. On the target, in $dir: docker load -i autocity-image.tar.gz, then .env and docker compose up -d (docs/deploy.md)"
