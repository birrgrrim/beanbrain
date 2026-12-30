# Shared by the server scripts. Sourced, not run.

SERVICE_USER="${BEANBRAIN_USER:-services}"
ROOT="${BEANBRAIN_ROOT:-/Users/services/beanbrain}"
LABEL=com.beanbrain.server
DAEMONS="${BEANBRAIN_DAEMONS:-/Library/LaunchDaemons}"
PLIST="$DAEMONS/$LABEL.plist"
HEALTH_URL=http://127.0.0.1:8001/api/health

require_root() {
	if [[ "$(id -u)" != 0 ]]; then
		echo "Run this with sudo" >&2
		exit 1
	fi
}

as_service() {
	sudo -u "$SERVICE_USER" env \
		HOME="$ROOT" \
		UV_CACHE_DIR="$ROOT/.cache/uv" \
		UV_PYTHON_INSTALL_DIR="$ROOT/python" \
		UV_PYTHON_PREFERENCE=only-managed \
		BEANBRAIN_DATA_DIR="$ROOT/data" \
		"$@"
}

stop_server() {
	launchctl bootout "system/$LABEL" 2>/dev/null || true
	# Stopping is asynchronous, and starting too early fails.
	for _ in {1..30}; do
		launchctl print "system/$LABEL" >/dev/null 2>&1 || return 0
		sleep 1
	done
	echo "The server did not stop" >&2
	return 1
}

start_server() {
	launchctl enable "system/$LABEL"
	launchctl bootstrap system "$PLIST"
	for _ in {1..60}; do
		if curl -fsS --max-time 2 "$HEALTH_URL" >/dev/null 2>&1; then return 0; fi
		sleep 1
	done
	echo "The server is not healthy. See $ROOT/logs/server.log" >&2
	return 1
}

# Replaces the link in one step.
use_release() {
	ln -sfn "releases/$1" "$ROOT/current.new"
	mv -fh "$ROOT/current.new" "$ROOT/current"
}

restore_backup() {
	(cd "$ROOT/current/backend" && as_service .venv/bin/python -m app.restore "$1")
}
