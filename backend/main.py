from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.scan_routes import router as scan_router
from backend.api.report_routes import router as report_router
from backend.api.auth_routes import router as auth_router

# Import models so SQLAlchemy registers all database tables.
from backend.database import models
from backend.database.connection import create_database_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create database tables when the application starts.
    create_database_tables()
    yield


app = FastAPI(
    title="AICUXORA Security Backend",
    description="AI security analysis and protection API.",
    version="1.0.0",
    lifespan=lifespan,
)


# Authentication endpoints
app.include_router(auth_router)
app.include_router(scan_router)
app.include_router(report_router)


@app.get("/")
def root():
    return {
        "project": "AICUXORA",
        "message": "Security backend is running.",
        "status": "active",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "configured",
    }
