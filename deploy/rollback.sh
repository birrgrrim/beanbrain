#!/bin/bash
# Lists the installed releases, or switches to one, optionally restoring a backup as well.
# Usage: sudo deploy/rollback.sh [RELEASE [BACKUP]]
#
# If the newer release changed the schema, the older one needs a backup from before that.
# Anything entered after that backup is lost from the database, but stays in the backup
# made while restoring.
set -euo pipefail
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"
require_root
cd "$ROOT"

if [[ $# -eq 0 ]]; then
	echo "Now: $(basename "$(readlink current)")"
	echo "Releases:" && ls -1 releases
	echo "Backups:" && ls -1 data/backups
	exit 0
fi
backup=""
if [[ $# -ge 2 ]]; then backup="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"; fi
[[ -d "releases/$1" ]] || { echo "No release $1" >&2; exit 1; }

stop_server
if [[ -n "$backup" ]]; then restore_backup "$backup"; fi
use_release "$1"
start_server
echo "BeanBrain $1 is running"
