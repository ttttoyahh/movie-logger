FROM python:3.12-slim

WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY seed ./seed

EXPOSE 8000
# WORKERS is set in docker-compose.yml; keep it the same on both servers.
CMD uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers ${WORKERS:-2}
