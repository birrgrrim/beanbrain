#!/bin/bash
# Builds a release and installs it over SSH. Asks for the sudo password of the server.
set -euo pipefail
cd "$(dirname "$0")/.."

host="${1:-}"
if [[ -z "$host" ]]; then
	echo "Usage: make deploy HOST=name" >&2
	exit 1
fi
archive="$(deploy/release.sh | tail -1)"
remote="$(ssh "$host" mktemp -d)"
scp -q "$archive" "$host:$remote/release.tar.gz"
ssh "$host" "tar -xzf '$remote/release.tar.gz' -C '$remote' ./deploy"
status=0
ssh -t "$host" "sudo '$remote/deploy/install.sh' '$remote/release.tar.gz'" || status=$?
ssh "$host" "rm -rf '$remote'"
exit "$status"
