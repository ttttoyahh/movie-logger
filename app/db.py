"""Database connection pool shared by all requests."""
import os

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://movies:movies@localhost:5432/movielogger"
)
POOL_SIZE = int(os.environ.get("DB_POOL_SIZE", "10"))

pool = ConnectionPool(
    DATABASE_URL,
    min_size=1,
    max_size=POOL_SIZE,
    kwargs={"row_factory": dict_row},
    # Test each connection before use, so the app recovers by itself after the
    # database restarts or is restored (instead of failing the first requests).
    check=ConnectionPool.check_connection,
    open=False,  # opened when the app starts (see main.py)
)


def fetch_all(sql, params=()):
    with pool.connection() as conn:
        return conn.execute(sql, params).fetchall()


def fetch_one(sql, params=()):
    with pool.connection() as conn:
        return conn.execute(sql, params).fetchone()
