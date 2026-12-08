#!/usr/bin/env bash
# Delete the database and rebuild it from a backup, and time it (Day 5 test).
#   ./scripts/restore.sh backups/movielogger_20261208_030000.dump
#
# Run ./scripts/check_data.sh before AND after, and compare the output to
# prove no data was lost.
set -euo pipefail
cd "$(dirname "$0")/.."

file="${1:?usage: $0 backups/<file>.dump}"
[ -s "$file" ] || { echo "No such backup: $file" >&2; exit 1; }

read -r -p "This DELETES the current database and restores $file. Type yes: " ok
[ "$ok" = "yes" ] || { echo "Cancelled."; exit 1; }

start=$(date +%s.%N)
docker compose exec -T db dropdb   -U movies --force --if-exists movielogger
docker compose exec -T db createdb -U movies movielogger
docker compose exec -T db pg_restore -U movies -d movielogger --no-owner < "$file"
end=$(date +%s.%N)

printf 'Restore finished in %.2f s\n' "$(awk "BEGIN{print $end - $start}")"
echo "Now run ./scripts/check_data.sh and compare with the 'before' output."
