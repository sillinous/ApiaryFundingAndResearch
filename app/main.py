from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints import agents as agents_router
from app.api.v1.endpoints import findings as findings_router
from app.api.v1.endpoints import questions as questions_router
from app.core.config import get_settings
from app.db.init_db import init_db

settings = get_settings()
init_db()

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(questions_router.router, prefix="/api/v1")
app.include_router(findings_router.router, prefix="/api/v1")
app.include_router(agents_router.router, prefix="/api/v1")


@app.get("/healthz", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
