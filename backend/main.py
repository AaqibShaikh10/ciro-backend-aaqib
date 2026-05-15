"""
CIRO — Crisis Intelligence & Response Orchestrator
FastAPI application entry point.
Saad's file. Initializes the app, loads env, mounts all routes.
"""

import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from api.websocket import websocket_router

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs on startup and shutdown."""
    print("=" * 50)
    print("CIRO Backend Starting...")
    print("API docs: http://localhost:8000/docs")
    print("=" * 50)
    yield
    print("CIRO Backend Shutting down.")


app = FastAPI(
    title="CIRO — Crisis Intelligence & Response Orchestrator",
    description="AI Seekho 2026 Hackathon · Backend API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow Flutter app to connect from any origin during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(router, prefix="/api")
app.include_router(websocket_router)


@app.get("/")
async def root():
    return {
        "system": "CIRO",
        "status": "running",
        "description": "Crisis Intelligence & Response Orchestrator",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
