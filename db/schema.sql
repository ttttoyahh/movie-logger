-- Movie Logger schema.
-- Postgres runs this automatically the FIRST time the database volume is created
-- (it is mounted into /docker-entrypoint-initdb.d in docker-compose.yml).

CREATE TABLE IF NOT EXISTS users (
    id          SERIAL PRIMARY KEY,
    username    TEXT UNIQUE NOT NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS movies (
    id      INTEGER PRIMARY KEY,          -- MovieLens movieId
    title   TEXT NOT NULL,                -- title without the "(1995)" part
    year    INTEGER,                      -- NULL when MovieLens has no year
    genres  TEXT                          -- e.g. "Comedy|Drama"
);

CREATE TABLE IF NOT EXISTS logs (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    movie_id    INTEGER NOT NULL REFERENCES movies(id),
    rating      NUMERIC(2,1) NOT NULL CHECK (rating BETWEEN 0.5 AND 5),
    review      TEXT,
    watched_on  DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at  TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS logs_movie_idx      ON logs (movie_id);
CREATE INDEX IF NOT EXISTS logs_user_date_idx  ON logs (user_id, watched_on DESC);
