"""FastAPI entry point.  Run:  uvicorn app.main:app --reload --port 8000
Swagger UI: http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routers import admin, auth, candidate
from .services.ai_service import ai_status

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "REST API for the AI-Assisted Coding Challenge Assessment Platform.\n\n"
        "1. Call **POST /api/auth/login** (e.g. admin@promptforge.dev / Forge@Admin1).\n"
        "2. Click **Authorize** and paste the `access_token`.\n\n"
        "Hidden test data and injected-bug details are only returned by administrator endpoints."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.include_router(auth.router)
app.include_router(candidate.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["System"])
def health():
    return {"status": "ok"}


@app.get("/api/system/status", tags=["System"], summary="AI mode and code-execution mode")
def system_status():
    s = get_settings()
    return {
        "ai": ai_status(),
        "execution": {
            "mode": s.execution_mode,
            "isolated": s.execution_mode != "local",
            "warning": None if s.execution_mode != "local" else
            "EXECUTION_MODE=local runs code WITHOUT container isolation. Development only.",
            "limits": {"timeout_seconds": s.exec_timeout_seconds, "memory_mb": s.exec_memory_mb,
                       "cpus": s.exec_cpus, "network": "none"},
        },
    }
