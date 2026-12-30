#!/bin/bash
# Moves BeanBrain 0.3 (separate backend and frontend daemons) to the installed release: its data,
# then its site in Caddy. If anything fails, the old daemons and the old site come back.
# Needed once. Usage: sudo deploy/take-over.sh
set -euo pipefail
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"
require_root

CADDY_DIR="${BEANBRAIN_CADDY_DIR:-/Users/services/caddy}"
CADDY_LABEL=com.services.caddy
CADDY="$(command -v caddy || echo /opt/homebrew/bin/caddy)"
old_site="$CADDY_DIR/sites/com.beanbrain.caddy.caddy"
new_site="$CADDY_DIR/sites/beanbrain.caddy"
old_api="${BEANBRAIN_OLD_API:-http://127.0.0.1:8000}"
new_api=http://127.0.0.1:8001/api
old_daemons=(com.beanbrain.backend com.beanbrain.frontend com.beanbrain.backup)
replaced="$ROOT/replaced"

[[ -f "$old_site" ]] || { echo "No $old_site: nothing to take over" >&2; exit 1; }
curl -fsS "$new_api/health" >/dev/null || { echo "Install the release first" >&2; exit 1; }

# What must be the same before and after.
summary() {
	for path in coffees tasters grinders brew-setups roasteries; do
		curl -fsS "$1/$path/" | shasum
	done
}
restart_caddy() {
	launchctl kickstart -k "system/$CADDY_LABEL"
	sleep 3
}
undo() {
	trap - EXIT
	set +e
	echo "Failed. Going back to the old version" >&2
	if [[ -f "$replaced/com.beanbrain.caddy.caddy" ]]; then
		rm -f "$new_site"
		mv "$replaced/com.beanbrain.caddy.caddy" "$old_site"
		restart_caddy
	fi
	for label in "${old_daemons[@]}"; do
		if [[ -f "$replaced/$label.plist" ]]; then mv "$replaced/$label.plist" "$DAEMONS/"; fi
		launchctl bootstrap system "$DAEMONS/$label.plist" 2>/dev/null || true
	done
	exit 1
}

install -d -o "$SERVICE_USER" -g staff -m 755 "$replaced" "$ROOT/data/avatars"
before="$(summary "$old_api")"
trap undo EXIT

# Nothing may be written to the old database after it is copied.
launchctl bootout system/com.beanbrain.backend
for _ in {1..30}; do
	curl -s --max-time 1 "$old_api/health" >/dev/null || break
	sleep 1
done
stop_server
restore_backup "$ROOT/backend/beanbrain.db"
cp -R "$ROOT/backend/avatars/." "$ROOT/data/avatars/"
chown -R "$SERVICE_USER":staff "$ROOT/data/avatars"
start_server
[[ "$(summary "$new_api")" == "$before" ]] || { echo "The data differs" >&2; false; }

# The same addresses, one server behind them.
addresses="$(head -1 "$old_site")"
host="$(sed 's/[:, {].*//' <<<"$addresses")"
mv "$old_site" "$replaced/"
printf '%s\n\treverse_proxy 127.0.0.1:8001\n}\n' "$addresses" >"$new_site"
chmod 644 "$new_site"
as_service "$CADDY" validate --config "$CADDY_DIR/Caddyfile" --adapter caddyfile
restart_caddy
curl -fsS -H "Host: $host" "${BEANBRAIN_SITE_URL:-http://127.0.0.1}/api/health" | grep -q version

for label in "${old_daemons[@]}"; do
	launchctl bootout "system/$label" 2>/dev/null || true
	if [[ -f "$DAEMONS/$label.plist" ]]; then mv "$DAEMONS/$label.plist" "$replaced/"; fi
done
trap - EXIT
echo "BeanBrain now runs from $ROOT/current. The old daemons and site are in $replaced"
