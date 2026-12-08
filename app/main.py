"""Movie Logger: a small Letterboxd-style app for the self-hosted vs. cloud study.

JSON API (used by the load tests):
    GET  /api/movies/search?q=toy      search titles
    GET  /api/movies/{id}              movie info, average rating, latest logs
    GET  /api/users/{id}/diary         a user's logged movies, newest first
    POST /api/logs                     log a movie
    GET  /health                       200 if the app AND database respond

HTML pages (for the demo):
    /                  search page
    /movies/{id}       movie page with a "log this movie" form
    /users/{id}        diary page
"""
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator

from .db import fetch_all, fetch_one, pool


@asynccontextmanager
async def lifespan(app):
    pool.open(wait=True, timeout=30)
    yield
    pool.close()


app = FastAPI(title="Movie Logger", lifespan=lifespan)
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


# ---------------------------------------------------------------- queries
# Each query lives in one function so the API and the HTML pages run the same SQL.

def search_movies(q: str, limit: int = 20):
    # Most-logged matches first, so "star" finds Star Wars before obscure titles.
    return fetch_all(
        """
        SELECT m.id, m.title, m.year, m.genres,
               COUNT(l.id)                 AS num_logs,
               ROUND(AVG(l.rating), 2)     AS avg_rating
        FROM movies m
        LEFT JOIN logs l ON l.movie_id = m.id
        WHERE m.title ILIKE %s
        GROUP BY m.id
        ORDER BY num_logs DESC, m.title
        LIMIT %s
        """,
        (f"%{q}%", limit),
    )


def get_movie(movie_id: int):
    movie = fetch_one(
        """
        SELECT m.id, m.title, m.year, m.genres,
               COUNT(l.id)                 AS num_logs,
               ROUND(AVG(l.rating), 2)     AS avg_rating
        FROM movies m
        LEFT JOIN logs l ON l.movie_id = m.id
        WHERE m.id = %s
        GROUP BY m.id
        """,
        (movie_id,),
    )
    if movie is None:
        return None
    movie["recent_logs"] = fetch_all(
        """
        SELECT l.id, l.user_id, u.username, l.rating, l.review, l.watched_on
        FROM logs l JOIN users u ON u.id = l.user_id
        WHERE l.movie_id = %s
        ORDER BY l.watched_on DESC, l.id DESC
        LIMIT 10
        """,
        (movie_id,),
    )
    return movie


def get_diary(user_id: int, limit: int = 50):
    user = fetch_one("SELECT id, username FROM users WHERE id = %s", (user_id,))
    if user is None:
        return None
    user["entries"] = fetch_all(
        """
        SELECT l.id, l.movie_id, m.title, m.year, l.rating, l.review, l.watched_on
        FROM logs l JOIN movies m ON m.id = l.movie_id
        WHERE l.user_id = %s
        ORDER BY l.watched_on DESC, l.id DESC
        LIMIT %s
        """,
        (user_id, limit),
    )
    return user


def insert_log(user_id, movie_id, rating, review, watched_on):
    try:
        row = fetch_one(
            """
            INSERT INTO logs (user_id, movie_id, rating, review, watched_on)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
            """,
            (user_id, movie_id, rating, review, watched_on),
        )
    except Exception as exc:  # foreign key: unknown user or movie
        if "foreign key" in str(exc).lower():
            raise HTTPException(404, "Unknown user_id or movie_id")
        raise
    return row["id"]


# ---------------------------------------------------------------- JSON API

class LogIn(BaseModel):
    user_id: int
    movie_id: int
    rating: float = Field(ge=0.5, le=5)
    review: str | None = Field(default=None, max_length=2000)
    watched_on: date | None = None

    @field_validator("rating")
    @classmethod
    def half_stars(cls, v):
        if (v * 2) != int(v * 2):
            raise ValueError("rating must be in half-star steps (0.5, 1.0, ... 5.0)")
        return v


@app.get("/health")
def health():
    try:
        fetch_one("SELECT 1 AS ok")
    except Exception:
        return JSONResponse({"status": "db_unavailable"}, status_code=503)
    return {"status": "ok"}


@app.get("/api/movies/search")
def api_search(q: str, limit: int = 20):
    return search_movies(q, max(1, min(limit, 100)))


@app.get("/api/movies/{movie_id}")
def api_movie(movie_id: int):
    movie = get_movie(movie_id)
    if movie is None:
        raise HTTPException(404, "Movie not found")
    return movie


@app.get("/api/users/{user_id}/diary")
def api_diary(user_id: int, limit: int = 50):
    diary = get_diary(user_id, max(1, min(limit, 200)))
    if diary is None:
        raise HTTPException(404, "User not found")
    return diary


@app.post("/api/logs", status_code=201)
def api_create_log(log: LogIn):
    log_id = insert_log(
        log.user_id, log.movie_id, log.rating, log.review,
        log.watched_on or date.today(),
    )
    return {"id": log_id}


# ---------------------------------------------------------------- HTML pages

@app.get("/")
def page_search(request: Request, q: str = ""):
    results = search_movies(q) if q else []
    return templates.TemplateResponse(
        request, "search.html", {"q": q, "results": results}
    )


@app.get("/movies/{movie_id}")
def page_movie(request: Request, movie_id: int):
    movie = get_movie(movie_id)
    if movie is None:
        raise HTTPException(404, "Movie not found")
    return templates.TemplateResponse(request, "movie.html", {"movie": movie})


@app.post("/movies/{movie_id}/log")
def page_log_movie(
    movie_id: int,
    user_id: int = Form(...),
    rating: float = Form(...),
    review: str = Form(""),
):
    LogIn(user_id=user_id, movie_id=movie_id, rating=rating)  # same validation as API
    insert_log(user_id, movie_id, rating, review or None, date.today())
    return RedirectResponse(f"/users/{user_id}", status_code=303)


@app.get("/users/{user_id}")
def page_diary(request: Request, user_id: int):
    diary = get_diary(user_id)
    if diary is None:
        raise HTTPException(404, "User not found")
    return templates.TemplateResponse(request, "diary.html", {"user": diary})
