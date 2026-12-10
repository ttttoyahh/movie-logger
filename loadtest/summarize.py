"""Turn the k6 result files into tables.

    python3 loadtest/summarize.py

Reads   results/<mode>/<server>_<vus>vu_run<n>.json   (k6 --summary-export files)
        results/<mode>/baseline_health.csv
Writes  results/<mode>/summary_runs.csv     one row per run
        results/<mode>/summary_by_level.csv  median of the runs per server and load level
and prints the by-level table. Uses only the Python standard library.
"""
import csv
import json
import re
import statistics
from pathlib import Path

FILE_RE = re.compile(r"^(?P<server>self|cloud)_(?P<vus>\d+)vu_run(?P<run>\d+)\.json$")
ENDPOINTS = ["movie", "search", "diary", "log"]


def metric(m, name, stat):
    return (m.get(name) or {}).get(stat)


def read_run(path):
    m = json.loads(path.read_text())["metrics"]
    failed = m.get("http_req_failed") or {}
    row = {
        "requests": metric(m, "http_reqs", "count"),
        "req_per_s": metric(m, "http_reqs", "rate"),
        "error_pct": 100 * failed.get("value", 0),
        "lat_avg_ms": metric(m, "http_req_duration", "avg"),
        "lat_med_ms": metric(m, "http_req_duration", "med"),
        "lat_p95_ms": metric(m, "http_req_duration", "p(95)"),
        "lat_p99_ms": metric(m, "http_req_duration", "p(99)"),
        "lat_max_ms": metric(m, "http_req_duration", "max"),
    }
    for ep in ENDPOINTS:
        row[f"{ep}_p95_ms"] = metric(m, f"http_req_duration{{name:{ep}}}", "p(95)")
    return row


def fmt(v):
    return "" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))


def summarize(folder):
    runs = []
    for path in sorted(folder.glob("*.json")):
        match = FILE_RE.match(path.name)
        if not match:
            continue
        try:
            row = read_run(path)
        except (json.JSONDecodeError, KeyError) as exc:
            print(f"  skipping {path.name}: {exc}")
            continue
        runs.append({"server": match["server"], "vus": int(match["vus"]),
                     "run": int(match["run"]), **row})
    if not runs:
        return

    runs.sort(key=lambda r: (r["vus"], r["server"], r["run"]))
    cols = list(runs[0].keys())
    with open(folder / "summary_runs.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in runs:
            w.writerow([fmt(r[c]) for c in cols])

    # Network baseline (median /health time per server, in ms)
    baseline = {}
    bfile = folder / "baseline_health.csv"
    if bfile.exists():
        times = {}
        for r in csv.DictReader(open(bfile)):
            times.setdefault(r["server"], []).append(float(r["seconds"]) * 1000)
        baseline = {s: statistics.median(v) for s, v in times.items()}

    # Median across repeated runs, plus run-to-run spread of p95
    groups = {}
    for r in runs:
        groups.setdefault((r["server"], r["vus"]), []).append(r)
    level_cols = ["server", "vus", "runs", "req_per_s", "error_pct", "lat_med_ms",
                  "lat_p95_ms", "lat_p99_ms", "p95_min_ms", "p95_max_ms",
                  "health_baseline_ms", "est_app_med_ms"] + [f"{e}_p95_ms" for e in ENDPOINTS]
    levels = []
    for (server, vus), rs in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        med = lambda key: statistics.median([r[key] for r in rs if r[key] is not None]) \
            if any(r[key] is not None for r in rs) else None
        p95s = [r["lat_p95_ms"] for r in rs if r["lat_p95_ms"] is not None]
        base = baseline.get(server)
        row = {
            "server": server, "vus": vus, "runs": len(rs),
            "req_per_s": med("req_per_s"), "error_pct": med("error_pct"),
            "lat_med_ms": med("lat_med_ms"), "lat_p95_ms": med("lat_p95_ms"),
            "lat_p99_ms": med("lat_p99_ms"),
            "p95_min_ms": min(p95s) if p95s else None,
            "p95_max_ms": max(p95s) if p95s else None,
            "health_baseline_ms": base,
            "est_app_med_ms": (med("lat_med_ms") - base) if base is not None and med("lat_med_ms") is not None else None,
        }
        for ep in ENDPOINTS:
            row[f"{ep}_p95_ms"] = med(f"{ep}_p95_ms")
        levels.append(row)

    with open(folder / "summary_by_level.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(level_cols)
        for r in levels:
            w.writerow([fmt(r[c]) for c in level_cols])

    print(f"\n== {folder}  ({len(runs)} runs)")
    show = ["server", "vus", "runs", "req_per_s", "error_pct", "lat_med_ms", "lat_p95_ms",
            "p95_min_ms", "p95_max_ms", "health_baseline_ms", "est_app_med_ms"]
    widths = [max(len(c), 8) for c in show]
    print("  ".join(c.rjust(wd) for c, wd in zip(show, widths)))
    for r in levels:
        print("  ".join(fmt(r[c]).rjust(wd) for c, wd in zip(show, widths)))
    print(f"Saved {folder/'summary_runs.csv'} and {folder/'summary_by_level.csv'}")


def main():
    root = Path(__file__).resolve().parent.parent / "results"
    folders = [p for p in sorted(root.glob("*")) if p.is_dir()]
    if not folders:
        print("No results/ folders yet. Run loadtest/run_all.sh first.")
    for folder in folders:
        summarize(folder)


if __name__ == "__main__":
    main()
