"""
Database connection setup. Postgres-only (Neon in production, a local
Postgres instance for development) - see README for setup.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

# pool_pre_ping avoids errors from Neon's free-tier compute suspending after
# a few minutes of inactivity - it checks a connection is alive before
# handing it out instead of failing on a stale one.
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
