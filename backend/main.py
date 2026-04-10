"""Application entry point.

Uses the modern `lifespan` context manager instead of deprecated on_event.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import auth, barcode, history, image, main as main_router, voice_agent
from backend.dependencies import init_infrastructure, shutdown_infrastructure
from backend.init_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---------- Startup ----------
    await init_db()
    print("Database initialized")

    await init_infrastructure()
    print("Infrastructure initialized (rate limiter, OpenAI client, barcode parser)")

    print("Application started")

    yield

    # ---------- Shutdown ----------
    print("Application shutting down")
    await shutdown_infrastructure()
    print("Infrastructure shutdown complete")


app = FastAPI(
    title="FastAPI Application",
    description="FastAPI application with PostgreSQL and JWT authentication",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(main_router.router)
app.include_router(barcode.router)
app.include_router(image.router)
app.include_router(voice_agent.router)
app.include_router(history.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
