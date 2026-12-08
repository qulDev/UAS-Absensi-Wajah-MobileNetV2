import os

import psycopg
from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Absensi Kelompok 17",
    openapi_url=None if os.getenv("APP_ENV") == "server" else "/api/openapi.json",
    docs_url="/api/docs",
    redoc_url=None,
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/ready")
def ready():
    try:
        with psycopg.connect(connect_timeout=3) as db:
            db.execute("SELECT 1 FROM students, attendance LIMIT 0")
    except psycopg.Error:
        raise HTTPException(503, "Database belum siap") from None
    return {"status": "ok"}
