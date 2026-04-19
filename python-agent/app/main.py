"""Python Agent — FastAPI application entry point."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.routers import jd, resume, routing
from app.schemas.routing import HealthResponse

VERSION = "0.1.0"

app = FastAPI(
    title="Python Agent",
    description=(
        "AI-powered backend for JobPilot.\n\n"
        "Three router groups:\n"
        "- **`/jd`** — JD classification and analysis\n"
        "- **`/resume`** — Resume skill extraction\n"
        "- **`/routing`** — Skill-routing decision engine\n"
    ),
    version=VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(jd.router)
app.include_router(resume.router)
app.include_router(routing.router)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(status="ok", version=VERSION)


@app.get("/", include_in_schema=False)
async def root() -> JSONResponse:
    return JSONResponse({"message": "Python Agent is running. See /docs for API reference."})
