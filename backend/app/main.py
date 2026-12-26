import os

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .registration import make_router

app = FastAPI(
    title="Absensi Kelompok 17",
    openapi_url=None if os.getenv("APP_ENV") == "server" else "/api/openapi.json",
    docs_url="/api/docs",
    redoc_url=None,
)


if os.getenv("APP_ENV") != "server" and os.getenv("REGISTRATION_DEMO") in {"postgres", "memory"}:
    app.include_router(make_router(os.environ["REGISTRATION_DEMO"]))


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    return JSONResponse({"detail": "Masukan tidak valid."}, status_code=422)


@app.exception_handler(psycopg.Error)
async def database_error(request, exc):
    return JSONResponse({"detail": "Database belum siap."}, status_code=503)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/ready")
def ready():
    try:
        with psycopg.connect(connect_timeout=3) as db:
            db.execute("SELECT 1 FROM students, attendance LIMIT 0")
            if os.getenv("APP_ENV") != "server" and os.getenv("REGISTRATION_DEMO") == "postgres":
                db.execute("SELECT 1 FROM demo_students, demo_enrollments, demo_attendance LIMIT 0")
    except psycopg.Error:
        raise HTTPException(503, "Database belum siap") from None
    return {"status": "ok"}
