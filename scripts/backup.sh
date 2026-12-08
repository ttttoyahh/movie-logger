#!/usr/bin/env bash
# Back up the database to backups/ and keep the 7 newest backups.
#   ./scripts/backup.sh
# Nightly at 3 AM (crontab -e):
#   0 3 * * * /home/YOU/movie-logger/scripts/backup.sh >> /home/YOU/backup.log 2>&1
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups

file="backups/movielogger_$(date +%Y%m%d_%H%M%S).dump"
start=$(date +%s.%N)
docker compose exec -T db pg_dump -U movies -d movielogger -Fc > "$file"
end=$(date +%s.%N)

if [ ! -s "$file" ]; then
  echo "$(date -Is) BACKUP FAILED: $file is empty" >&2
  rm -f "$file"
  exit 1
fi

printf '%s backup ok: %s (%s) in %.2f s\n' \
  "$(date -Is)" "$file" "$(du -h "$file" | cut -f1)" "$(awk "BEGIN{print $end - $start}")"

# Keep only the 7 newest backups.
ls -1t backups/movielogger_*.dump | tail -n +8 | xargs -r rm --
