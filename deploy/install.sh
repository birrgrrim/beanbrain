#!/bin/bash
# Installs a release on the server and starts it. Goes back to the previous one if that fails.
# Usage: sudo deploy/install.sh release.tar.gz
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/lib.sh"
require_root
archive="$1"
name="$(tar -xzOf "$archive" ./RELEASE)"
release="$ROOT/releases/$name"
UV="$(command -v uv || echo /opt/homebrew/bin/uv)"

install -d -o "$SERVICE_USER" -g staff -m 755 "$ROOT" "$ROOT/releases" "$ROOT/logs"
install -d -o "$SERVICE_USER" -g staff -m 755 "$ROOT/data"
# Whoever copies backups away leaves a note here.
install -d -o "$SERVICE_USER" -g staff -m 775 "$ROOT/offsite"
cd "$ROOT"

previous="$(basename "$(readlink current || true)")"
if [[ "$name" != "$previous" ]]; then
	rm -rf "$release"
	mkdir "$release"
	tar -xzf "$archive" -C "$release" --no-same-owner
	chown -R "$SERVICE_USER":staff "$release"
	(cd "$release/backend" && as_service "$UV" sync --locked --no-dev --quiet)
fi

list_backups() { ls -1 "$ROOT/data/backups" 2>/dev/null | grep '\.db$' | sort || true; }

# Every update starts with a fresh backup.
if [[ -s data/beanbrain.db ]]; then
	(cd "$release/backend" && as_service .venv/bin/python -m app.backup)
fi
stop_server
before="$(list_backups)"
use_release "$name"
install -o root -g wheel -m 644 "$release/deploy/launchd/$LABEL.plist" "$PLIST"
if start_server; then
	echo "BeanBrain $name is running"
	# Keep the five newest and the one in use.
	ls -1 releases | sort -r | tail -n +6 | grep -vx "$name" | while read -r old; do
		rm -rf "$ROOT/releases/$old"
	done || true
	exit 0
fi

echo "Release $name failed to start" >&2
stop_server
if [[ -z "$previous" || "$previous" == "$name" ]]; then exit 1; fi
# A backup that appeared just now was made before a migration. The old code needs that schema.
made="$(comm -13 <(echo "$before") <(list_backups) | head -1)"
if [[ -n "$made" ]]; then restore_backup "$ROOT/data/backups/$made"; fi
use_release "$previous"
start_server && echo "Went back to $previous" >&2
exit 1
