from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  (registers all tables on Base.metadata)
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models.category import Category
from app.routers import attachments, auth, categories, comments, dashboard, projects, tasks, users
from app.utils.defaults import DEFAULT_CATEGORIES


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _seed_default_categories()
    yield


app = FastAPI(
    title="WorkForge API",
    description="Internal business management system - tasks, projects, and teams.",
    version="1.0.0",
    lifespan=lifespan,
)

# In local dev the frontend runs on Vite's default port. Update this list
# (or load it from an env var) once you have a real deployment domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(categories.router)
app.include_router(tasks.router)
app.include_router(comments.router)
app.include_router(attachments.router)
app.include_router(dashboard.router)

app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")


def _seed_default_categories():
    """Insert the standard category set once, the first time the app runs."""
    db = SessionLocal()
    try:
        if db.query(Category).count() == 0:
            for name in DEFAULT_CATEGORIES:
                db.add(Category(name=name, is_default=True))
            db.commit()
    finally:
        db.close()


@app.get("/")
def root():
    return {"status": "ok", "service": "WorkForge API"}


@app.get("/health")
def health():
    return {"status": "healthy"}
