#!/bin/bash
# Packs the current commit and its built UI. Prints the path of the archive last.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -n "$(git status --porcelain)" ]]; then
	echo "Commit or stash your changes first" >&2
	exit 1
fi
name="$(TZ=UTC git log -1 --date=format-local:%Y%m%d%H%M --format=%cd-%h)"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
# The archive keeps this mode, and mktemp makes the folder private.
chmod 755 "$stage"

(cd frontend && npm ci --silent && npm run build) >&2
git archive HEAD backend deploy | tar -x -C "$stage"
mkdir "$stage/frontend"
cp -R frontend/build "$stage/frontend/build"
echo "$name" >"$stage/RELEASE"
mkdir -p release
# Without the macOS extras that other tar versions warn about.
COPYFILE_DISABLE=1 tar --no-xattrs -czf "release/beanbrain-$name.tar.gz" -C "$stage" .
echo "release/beanbrain-$name.tar.gz"
