#!/bin/bash
# Copies encrypted backups to a synced folder. Runs as the user who owns that folder.
# Usage: offsite-copy.sh SOURCE TARGET
set -euo pipefail
source="$1"
target="$2"

shopt -s nullglob
files=("$source"/*.age)
[[ ${#files[@]} -gt 0 ]] || exit 0
mkdir -p "$target"
newest=""
for file in "${files[@]}"; do
	name="$(basename "$file")"
	if [[ ! -e "$target/$name" ]]; then
		cp "$file" "$target/.$name.partial"
		mv "$target/.$name.partial" "$target/$name"
	fi
	# Names contain a timestamp, after a version and a schema number.
	if [[ "${name##*-}" > "${newest##*-}" ]]; then newest="$name"; fi
done
# Thin out along with the source, unless the source looks like it was wiped.
if [[ ${#files[@]} -ge 7 ]]; then
	for copy in "$target"/beanbrain-*.age; do
		[[ -e "$source/$(basename "$copy")" ]] || rm "$copy"
	done
fi
# BeanBrain warns when this gets old.
echo "$newest" >"$source/.copied"
