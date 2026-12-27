import os

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .registration import make_router
from .accounts import make_router as make_accounts_router
from .mobile_enrollment import enabled as mobile_demo_enabled


def recognition_enabled() -> bool:
    return os.getenv("ACCOUNTS_ENABLED") == "1" and os.getenv("RECOGNITION_ENABLED") == "1"

app = FastAPI(
    title="Absensi Kelompok 2",
    openapi_url=None if os.getenv("APP_ENV") == "server" else "/api/openapi.json",
    docs_url="/api/docs",
    redoc_url=None,
)


if os.getenv("APP_ENV") != "server" and os.getenv("REGISTRATION_DEMO") in {"postgres", "memory"}:
    app.include_router(make_router(os.environ["REGISTRATION_DEMO"]))

if os.getenv("ACCOUNTS_ENABLED") == "1":
    app.include_router(
        make_accounts_router(
            mobile_demo=mobile_demo_enabled(),
            recognition=recognition_enabled(),
        )
    )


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
            if os.getenv("ACCOUNTS_ENABLED") == "1":
                db.execute("SELECT 1 FROM accounts, account_sessions, account_tokens LIMIT 0")
            if recognition_enabled():
                db.execute("SELECT 1 FROM face_profiles LIMIT 0")
            if mobile_demo_enabled():
                db.execute("SELECT 1 FROM mobile_enrollment_demo LIMIT 0")
            if os.getenv("APP_ENV") != "server" and os.getenv("REGISTRATION_DEMO") == "postgres":
                db.execute("SELECT 1 FROM demo_students, demo_enrollments, demo_attendance LIMIT 0")
    except psycopg.Error:
        raise HTTPException(503, "Database belum siap") from None
    return {"status": "ok"}
