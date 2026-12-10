# Bypass test (no network): k6 run on each server against localhost:8000

Date: 2026-12-10, ~1:15-1:30 AM CST. Tool: grafana/k6 Docker image, --network host.
Workload: loadtest/k6_mixed.js, 1 minute per run, 1 run per level.
Purpose: separate server performance from network path, after the public test
showed 12-23% connection errors (EOF, dial timeout) on the self-hosted side.

| Server      | Users | Errors | Req/s | Median  | p95     | p99      | Max      |
|-------------|-------|--------|-------|---------|---------|----------|----------|
| Self-hosted | 50    | 0.00%  | 48.3  | 6.44 ms | 37.19 ms| 82.16 ms | 148.8 ms |
| Cloud       | 50    | 0.00%  | 49.2  | 2.75 ms | 16.23 ms| 97.48 ms | 193.0 ms |
| Self-hosted | 100   | 0.00%  | 96.5  | 3.75 ms | 23.86 ms| 119.92 ms| 171.9 ms |
| Cloud       | 100   | 0.00%  | 96.7  | 2.88 ms | 20.44 ms| 186.79 ms| 362.9 ms |

Finding: both servers handled 100 users with 0 errors. The public-test errors on the
self-hosted server came from the Tailscale Funnel tunnel, not the server.
