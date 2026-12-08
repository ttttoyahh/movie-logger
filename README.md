# Movie Logger: Self-Hosted vs. Public Cloud

A small Letterboxd-style movie-logging app (FastAPI + PostgreSQL) used to compare a
self-hosted server with a public-cloud VM on latency, throughput, recovery time,
setup effort and cost. CMP_SC 4530/7530 Cloud Computing project.

## What's in here

| Path | What it is |
|---|---|
| `app/` | FastAPI app: JSON API + 3 HTML pages |
| `db/schema.sql` | Tables and indexes (created automatically on first start) |
| `seed/load_movielens.py` | Loads the MovieLens dataset into the database |
| `loadtest/k6_mixed.js` | Mixed workload for load testing (Day 4) |
| `docker-compose.yml` | Runs the app and Postgres together |

## Dataset

MovieLens **ml-latest-small** (9,742 movies, 610 users, 100,836 ratings;
generated 2018-09-26), from <https://grouplens.org/datasets/movielens/>.
Unzip it so the files are at:

```
data/ml-latest-small/movies.csv
data/ml-latest-small/ratings.csv
```

Each rating becomes a diary log; the rating's timestamp becomes the "watched on" date.
Use the **same zip** on every server so they all start with identical data.

> F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and
> Context. ACM Transactions on Interactive Intelligent Systems 5, 4: 19:1–19:19.
> https://doi.org/10.1145/2827872

## Run it

```bash
docker compose up -d --build                              # start Postgres + app
docker compose run --rm app python seed/load_movielens.py # load data (one time, ~10 s)
```

Then open <http://localhost:8000>. Try searching "matrix", or open
<http://localhost:8000/users/1> for a diary.

Expected seed output: `Loaded 9742 movies, 610 users, 100836 logs.`

Useful commands:

```bash
docker compose ps                     # are both containers up?
docker compose logs -f app            # app logs
docker compose exec db psql -U movies -d movielogger   # SQL shell
docker compose down                   # stop (keeps the data)
docker compose down -v                # stop AND delete the database
```

## Deploy on a server (self-hosted or cloud)

```bash
git clone https://github.com/YOUR-USERNAME/movie-logger.git && cd movie-logger
cp .env.example .env && nano .env        # set POSTGRES_PASSWORD and SITE_DOMAIN
docker compose --profile https up -d --build
docker compose run --rm app python seed/load_movielens.py
```

`--profile https` also starts Caddy, which serves the site at `https://SITE_DOMAIN` with
a free Let's Encrypt certificate. The app port (8000) is bound to localhost only, and
Postgres is not exposed at all.

Backups (`scripts/`):

```bash
./scripts/backup.sh                    # pg_dump to backups/, keeps the 7 newest
./scripts/check_data.sh                # row counts + data fingerprint
./scripts/restore.sh backups/<file>    # drop DB, restore, print time taken
```

## API

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/movies/search?q=toy` | Search titles (most-logged first) |
| GET | `/api/movies/{id}` | Movie info, average rating, 10 latest logs |
| GET | `/api/users/{id}/diary` | A user's logs, newest first |
| POST | `/api/logs` | Log a movie: `{"user_id":1,"movie_id":1,"rating":4.5,"review":"..."}` |
| GET | `/health` | `200` only if the app **and** the database respond |

Quick check:

```bash
curl http://localhost:8000/health
curl "http://localhost:8000/api/movies/search?q=matrix"
curl -X POST http://localhost:8000/api/logs -H "Content-Type: application/json" \
     -d '{"user_id":1,"movie_id":2571,"rating":5,"review":"still great"}'
```

## Load test (Day 4)

Install [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/), then:

```bash
mkdir -p results
k6 run -e BASE_URL=http://localhost:8000 -e VUS=10 -e DURATION=2m \
       --summary-export results/local_10vu_run1.json loadtest/k6_mixed.js
```

Repeat for VUS = 10, 50, 100, three runs each, on each server, from the same client.

## Experiment settings (keep identical on both servers)

| Setting | Value |
|---|---|
| Postgres | `postgres:16` image |
| Python | 3.12 (`python:3.12-slim`), dependencies pinned in `requirements.txt` |
| Uvicorn workers | 2 (`WORKERS` in `docker-compose.yml`) |
| DB pool size | 10 (`DB_POOL_SIZE`) |
| Dataset | ml-latest-small, generated 2018-09-26 |
| k6 think time | 1 s average (`SLEEP`) |

## Security note

The default database password (`movies`) is for local testing only. Change it in
`docker-compose.yml` before putting either server on the internet, and don't publish
port 5432.
