"""
NyayaGraph FastAPI Backend Application

Central entry point conforming strictly to PRD v3:
- Uniform error format: {code, message, details} (Section 8.5, 9.8)
- Deterministic cryptographic pipeline
- Role-based session management
"""

import json
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import text

from app.db.session import engine, SessionLocal, REPO_ROOT
from app.db.models import Base, install_derived_views
from app.routers import session, admin, cases, orders, verify


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure tables and views exist
    Base.metadata.create_all(bind=engine)
    install_derived_views(engine)

    # Seed public bench keys to DB if present
    public_keys_file = REPO_ROOT / "seed" / "bench_keys_public.json"
    if public_keys_file.exists():
        with open(public_keys_file, "r") as f:
            public_keys = json.load(f)
        db = SessionLocal()
        try:
            for k in public_keys:
                db.execute(text("""
                    INSERT OR REPLACE INTO bench_keys (
                        bench_id, court_name, ed25519_public_key_hex,
                        key_status, valid_from, valid_to, revoked_at
                    ) VALUES (
                        :bench_id, :court_name, :ed25519_public_key_hex,
                        :key_status, :valid_from, :valid_to, :revoked_at
                    )
                """), k)
            db.commit()
        except Exception as e:
            db.rollback()
        finally:
            db.close()

    yield
    # Teardown logic if needed


app = FastAPI(
    title="NyayaGraph API",
    version="1.0.0",
    description="Judicial Document Integrity & Temporal Enforcement Platform",
    lifespan=lifespan,
)

# CORS setup for web frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Standardized error handling: {code, message, details} per Section 8.5 & 9.8
@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.detail,
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": "HTTP_ERROR",
            "message": str(exc.detail),
            "details": {},
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": {"errors": exc.errors()},
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": "INTERNAL",
            "message": "An internal server error occurred",
            "details": {},
        },
    )


# Include Routers
app.include_router(session.router)
app.include_router(admin.router)
app.include_router(cases.router)
app.include_router(orders.router)
app.include_router(verify.router)


@app.get("/")
def root():
    return {
        "service": "NyayaGraph API",
        "status": "online",
        "documentation": "/docs",
    }
