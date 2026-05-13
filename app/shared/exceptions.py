# app/shared/exceptions.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

def setup_exception_handlers(app: FastAPI):
    @app.exception_handler(IntegrityError)
    async def sqlalchemy_integrity_exception_handler(request: Request, exc: IntegrityError):
        # Capture uniqueness errors (e.g., duplicate email)
        return JSONResponse(
            status_code=400,
            content={"detail": "Data integrity error. Possible duplicate entry."},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error."},
        )