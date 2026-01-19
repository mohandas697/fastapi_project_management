from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import auth, users, projects, tasks
# from app.database import engine, Base
import os
from app.core.config import settings

# Create upload and error directories
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.ERROR_DIR, exist_ok=True)

app = FastAPI(
    title="Project Management API",
    description="FastAPI backend with authentication, CRUD operations",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(tasks.router)


@app.get("/")
def root():
    return {
        "message": "Project Management API",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}