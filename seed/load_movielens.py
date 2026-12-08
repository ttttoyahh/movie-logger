"""Load the MovieLens "ml-latest-small" dataset into the Movie Logger database.

    movies.csv  -> movies  (year split out of the title)
    ratings.csv -> users   (one user per MovieLens userId, named "user1", "user2", ...)
                -> logs    (one log per rating; the Unix timestamp becomes watched_on)

Usage (from the project folder, with the database running):
    docker compose run --rm app python seed/load_movielens.py
    docker compose run --rm app python seed/load_movielens.py --reset   # wipe and reload

Both servers in the experiment must be seeded from the SAME zip so they start
with identical data.
"""
import argparse
import csv
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

YEAR_RE = re.compile(r"\s*\((\d{4})(?:[-–]\d{4})?\)\s*$")
# MovieLens writes "Matrix, The" — move the article back to the front so
# searching "the matrix" works. Also handles "Postman, The (Postino, Il)".
ARTICLE_RE = re.compile(
    r"^(?P<main>.+?), (?P<art>The|A|An|La|Le|Les|Il|El|Das|Der|Die)(?P<rest>\s*\(.*\))?$"
)


def fix_article(title):
    m = ARTICLE_RE.match(title)
    if not m:
        return title
    return f"{m['art']} {m['main']}{m['rest'] or ''}"


def split_title(raw):
    """'Matrix, The (1999)' -> ('The Matrix', 1999); no year -> (title, None)."""
    raw = raw.strip()
    m = YEAR_RE.search(raw)
    if not m:
        return fix_article(raw), None
    return fix_article(raw[: m.start()].strip()), int(m.group(1))


def read_movies(path):
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            title, year = split_title(row["title"])
            genres = None if row["genres"] == "(no genres listed)" else row["genres"]
            yield int(row["movieId"]), title, year, genres


def read_ratings(path):
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ts = datetime.fromtimestamp(int(row["timestamp"]), tz=timezone.utc)
            yield int(row["userId"]), int(row["movieId"]), row["rating"], ts.date(), ts


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("data_dir", nargs="?", default="/data/ml-latest-small",
                        help="folder containing movies.csv and ratings.csv")
    parser.add_argument("--reset", action="store_true",
                        help="delete existing data before loading")
    args = parser.parse_args()

    data = Path(args.data_dir)
    for name in ("movies.csv", "ratings.csv"):
        if not (data / name).exists():
            sys.exit(f"Missing {data / name}. Unzip the MovieLens dataset into ./data first.")

    import psycopg  # imported here so --help works without the driver installed

    url = os.environ.get("DATABASE_URL",
                         "postgresql://movies:movies@localhost:5432/movielogger")
    with psycopg.connect(url) as conn:
        existing = conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
        if existing and not args.reset:
            sys.exit(f"Database already has {existing} movies. Use --reset to reload.")
        if args.reset:
            conn.execute("TRUNCATE logs, users, movies RESTART IDENTITY")

        with conn.cursor() as cur:
            with cur.copy("COPY movies (id, title, year, genres) FROM STDIN") as cp:
                n_movies = 0
                for row in read_movies(data / "movies.csv"):
                    cp.write_row(row)
                    n_movies += 1

            ratings = list(read_ratings(data / "ratings.csv"))
            user_ids = sorted({r[0] for r in ratings})
            with cur.copy("COPY users (id, username, created_at) FROM STDIN") as cp:
                first_seen = {}
                for uid, _, _, _, ts in ratings:
                    if uid not in first_seen or ts < first_seen[uid]:
                        first_seen[uid] = ts
                for uid in user_ids:
                    cp.write_row((uid, f"user{uid}", first_seen[uid].replace(tzinfo=None)))

            with cur.copy(
                "COPY logs (user_id, movie_id, rating, watched_on, created_at) FROM STDIN"
            ) as cp:
                for uid, mid, rating, day, ts in ratings:
                    cp.write_row((uid, mid, rating, day, ts.replace(tzinfo=None)))

            # Explicit ids were inserted, so move the id counters past them.
            cur.execute("SELECT setval('users_id_seq', (SELECT MAX(id) FROM users))")
            cur.execute("SELECT setval('logs_id_seq',  (SELECT MAX(id) FROM logs))")
            cur.execute("ANALYZE")

    print(f"Loaded {n_movies} movies, {len(user_ids)} users, {len(ratings)} logs.")


if __name__ == "__main__":
    main()
