#!/bin/bash
# Starts copying encrypted backups to a folder, by default in iCloud Drive.
# Run on the server as the user who owns the folder, without sudo.
# Usage: deploy/install-offsite.sh [FOLDER]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
target="${1:-$HOME/Library/Mobile Documents/com~apple~CloudDocs/BeanBrain Backups}"
source="${BEANBRAIN_ROOT:-/Users/services/beanbrain}/offsite"
label=com.beanbrain.offsite
script="$HOME/Library/Application Support/BeanBrain/offsite-copy.sh"
plist="$HOME/Library/LaunchAgents/$label.plist"

if [[ "$(id -u)" == 0 ]]; then
	echo "Run this without sudo" >&2
	exit 1
fi
mkdir -p "$(dirname "$script")" "$(dirname "$plist")" "$HOME/Library/Logs"
install -m 755 "$here/offsite-copy.sh" "$script"
rm -f "$plist"
plutil -create xml1 "$plist"
plutil -insert Label -string "$label" "$plist"
plutil -insert ProgramArguments -array "$plist"
for argument in /bin/bash "$script" "$source" "$target"; do
	plutil -insert ProgramArguments -string "$argument" -append "$plist"
done
plutil -insert RunAtLoad -bool true "$plist"
plutil -insert StartInterval -integer 1800 "$plist"
plutil -insert StandardErrorPath -string "$HOME/Library/Logs/beanbrain-offsite.log" "$plist"
if [[ -n "${BEANBRAIN_DRY_RUN:-}" ]]; then exit 0; fi
if ! launchctl print "gui/$(id -u)" >/dev/null 2>&1; then
	echo "Installed, but nobody is logged in here. Log in on the screen, and copying starts"
	exit 0
fi
launchctl bootout "gui/$(id -u)/$label" 2>/dev/null && sleep 2 || true
launchctl bootstrap "gui/$(id -u)" "$plist"
echo "Copying $source to $target every 30 minutes"
echo "If macOS asks to let bash use iCloud Drive, allow it. Errors: ~/Library/Logs/beanbrain-offsite.log"
