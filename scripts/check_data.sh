#!/usr/bin/env bash
# Print row counts and a fingerprint of the data. Run before and after a
# restore: if the output is identical, no data was lost.
#   ./scripts/check_data.sh
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose exec -T db psql -U movies -d movielogger -A -F ' | ' -c "
SELECT
  (SELECT COUNT(*) FROM movies) AS movies,
  (SELECT COUNT(*) FROM users)  AS users,
  (SELECT COUNT(*) FROM logs)   AS logs,
  (SELECT md5(string_agg(id || ':' || user_id || ':' || movie_id || ':' || rating
                         || ':' || watched_on, ',' ORDER BY id)) FROM logs) AS logs_fingerprint;"
