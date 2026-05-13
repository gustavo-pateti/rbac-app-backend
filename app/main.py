# app/main.py
import sys
from pathlib import Path

# Add the project root to sys.path so imports work correctly
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.features.auth.router import router as auth_router
from app.features.users.router import router as users_router
from app.shared.exceptions import setup_exception_handlers

def create_application() -> FastAPI:
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        docs_url="/docs",
    )

    # CORS configuration for separate repository
    if settings.BACKEND_CORS_ORIGINS:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # Route registration
    application.include_router(auth_router, prefix=settings.API_V1_STR)
    application.include_router(users_router, prefix=settings.API_V1_STR)
    
    # Health check for availability
    @application.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "available", "version": settings.VERSION}

    # Global error handling configuration
    setup_exception_handlers(application)

    return application

app = create_application()