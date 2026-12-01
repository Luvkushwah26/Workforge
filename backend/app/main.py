from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (registers all tables on Base.metadata)
from app.config import settings
from app.database import engine
from app.utils.migrations import require_schema_current
from app.utils.request_limits import RequestBodyLimit
from app.routers import attachments, auth, categories, comments, dashboard, projects, tasks, users
from app.routers import platform
from app.routers import task_v2
from app.routers import customers, crm
from app.routers import support, documents, integrations
from app.routers import finance
from app.routers import team, resources
from app.routers import operations


@asynccontextmanager
async def lifespan(app: FastAPI):
    require_schema_current(engine)
    yield


app = FastAPI(
    title="WorkForge API",
    description="Internal operations: work, customers, support, finance, team and shared resources.",
    version="2.0.0",
    lifespan=lifespan,
)

# In local dev the frontend runs on Vite's default port. In production, set
# CORS_ORIGINS in your environment to your deployed frontend's URL.
app.add_middleware(RequestBodyLimit, max_bytes=(settings.max_upload_mb + 1) * 1024 * 1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(categories.router)
app.include_router(task_v2.router)
app.include_router(tasks.router)
app.include_router(comments.router)
app.include_router(attachments.router)
app.include_router(dashboard.router)
app.include_router(platform.router)
app.include_router(customers.router)
app.include_router(crm.router)
app.include_router(support.router)
app.include_router(documents.router)
app.include_router(integrations.router)
app.include_router(finance.router)
app.include_router(team.router)
app.include_router(resources.router)
app.include_router(operations.router)

# Legacy /uploads paths are served by a permission-checked compatibility route.


@app.get("/")
def root():
    return {"status": "ok", "service": "WorkForge API"}


@app.get("/health")
def health():
    return {"status": "healthy"}
