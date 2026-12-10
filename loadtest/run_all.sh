#!/usr/bin/env bash
# Run the whole Day 4 experiment from the load-test VM.
#
#   ./loadtest/run_all.sh                 # main test: 10/50/100 users x 3 runs x 2 servers
#   MODE=stress ./loadtest/run_all.sh     # max throughput: no think time, 50 users
#
# Servers are alternated (and their order flipped every round) so neither
# one always gets the "earlier" or "later" time slot.
# Results go to results/<mode>/  — then run:  python3 loadtest/summarize.py
set -uo pipefail
cd "$(dirname "$0")/.."

SELF_URL="${SELF_URL:-https://selfhost.tail90c48a.ts.net}"
CLOUD_URL="${CLOUD_URL:-https://cloudofthemoviesproj.duckdns.org}"
MODE="${MODE:-main}"
RUNS="${RUNS:-3}"
DURATION="${DURATION:-2m}"
COOLDOWN="${COOLDOWN:-30}"            # seconds of rest between runs

if [ "$MODE" = "stress" ]; then
  VUS_LIST="${VUS_LIST:-50}"; SLEEP="${SLEEP:-0}"
else
  VUS_LIST="${VUS_LIST:-10 50 100}"; SLEEP="${SLEEP:-1}"
fi

OUT="results/$MODE"
mkdir -p "$OUT"
LOG="$OUT/run_log.txt"

command -v k6 >/dev/null || { echo "k6 is not installed." >&2; exit 1; }

# --- 1. Check both servers are up before spending 45 minutes -------------
for name in self cloud; do
  url=$([ "$name" = self ] && echo "$SELF_URL" || echo "$CLOUD_URL")
  if ! curl -fsS --max-time 10 "$url/health" >/dev/null; then
    echo "ERROR: $name server ($url) is not healthy. Fix it and rerun." >&2
    exit 1
  fi
done

# --- 2. Network baseline: 30 /health requests per server -----------------
# /health does almost no work, so its time is mostly network + HTTPS.
# Subtracting it from API latency estimates the time spent in the app.
echo "server,request,seconds" > "$OUT/baseline_health.csv"
for name in self cloud; do
  url=$([ "$name" = self ] && echo "$SELF_URL" || echo "$CLOUD_URL")
  for i in $(seq 1 30); do
    t=$(curl -s -o /dev/null -w '%{time_total}' "$url/health")
    echo "$name,$i,$t" >> "$OUT/baseline_health.csv"
  done
done
echo "Network baseline saved to $OUT/baseline_health.csv"

# --- 3. The load tests ----------------------------------------------------
total=$(( RUNS * $(echo $VUS_LIST | wc -w) * 2 ))
n=0
echo "$(date -Is) START mode=$MODE runs=$RUNS vus='$VUS_LIST' duration=$DURATION sleep=$SLEEP" | tee -a "$LOG"

for run in $(seq 1 "$RUNS"); do
  for vus in $VUS_LIST; do
    # Flip which server goes first on every other combination.
    if (( (run + vus) % 2 == 0 )); then order="self cloud"; else order="cloud self"; fi
    for name in $order; do
      url=$([ "$name" = self ] && echo "$SELF_URL" || echo "$CLOUD_URL")
      n=$((n + 1))
      file="$OUT/${name}_${vus}vu_run${run}.json"
      echo "$(date -Is) [$n/$total] $name  vus=$vus  run=$run" | tee -a "$LOG"
      k6 run --quiet \
        -e BASE_URL="$url" -e VUS="$vus" -e DURATION="$DURATION" -e SLEEP="$SLEEP" \
        --summary-export "$file" loadtest/k6_mixed.js > "$OUT/${name}_${vus}vu_run${run}.txt" 2>&1 \
        || echo "$(date -Is)   (k6 exited with an error; see the .txt file)" | tee -a "$LOG"
      sleep "$COOLDOWN"
    done
  done
done

echo "$(date -Is) DONE. Now run: python3 loadtest/summarize.py" | tee -a "$LOG"
