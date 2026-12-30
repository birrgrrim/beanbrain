#!/bin/bash
# Serves BeanBrain at https://DOMAIN through the Caddy shared by the sites of this server.
# Plain http://DOMAIN leads there. Other addresses, such as an IP, stay on plain HTTP.
# If the site does not answer afterwards, the previous one comes back.
# Usage: sudo deploy/install-site.sh DOMAIN [OTHER_ADDRESS...]
set -euo pipefail
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"
require_root
[[ $# -ge 1 ]] || { echo "Usage: sudo $0 DOMAIN [OTHER_ADDRESS...]" >&2; exit 1; }
domain="$1"
shift

CADDY_DIR="${BEANBRAIN_CADDY_DIR:-/Users/services/caddy}"
CADDY_LABEL=com.services.caddy
CADDY="$(command -v caddy || echo /opt/homebrew/bin/caddy)"
root_cert="$CADDY_DIR/root.crt"
site="$CADDY_DIR/sites/beanbrain.caddy"
[[ -f "$root_cert" ]] || { echo "No $root_cert: Caddy has no authority of its own here" >&2; exit 1; }

# Not in sites/, where Caddy would read it.
old="$(mktemp)"
had_site=""
if [[ -f "$site" ]]; then
	cp "$site" "$old"
	had_site=1
fi
restart_caddy() {
	launchctl kickstart -k "system/$CADDY_LABEL"
}
undo() {
	trap - EXIT
	set +e
	echo "Failed. Going back to the previous site" >&2
	if [[ -n "$had_site" ]]; then cat "$old" >"$site"; else rm -f "$site"; fi
	rm -f "$old"
	restart_caddy
	exit 1
}
trap undo EXIT

{
	printf '%s {\n\treverse_proxy 127.0.0.1:8001\n}\n' "$domain"
	for address in "$@"; do
		printf 'http://%s {\n\treverse_proxy 127.0.0.1:8001\n}\n' "$address"
	done
} >"$site"
chmod 644 "$site"
as_service "$CADDY" validate --config "$CADDY_DIR/Caddyfile" --adapter caddyfile
restart_caddy

# Checks the certificate the way a device that trusts the authority does.
healthy() {
	curl -fsS --max-time 3 --cacert "$root_cert" --resolve "$domain:443:127.0.0.1" \
		"https://$domain/api/health" 2>/dev/null | grep -q version
}
for _ in {1..20}; do
	if healthy; then
		trap - EXIT
		rm -f "$old"
		echo "BeanBrain is at https://$domain"
		echo "Devices have to trust $root_cert once"
		exit 0
	fi
	sleep 1
done
exit 1
