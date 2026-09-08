import os
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

# Always override app settings before importing it; never load real configuration.
TEST_URL = os.environ.get("WORKFORGE_TEST_DATABASE_URL")
os.environ["DATABASE_URL"] = TEST_URL or "postgresql://unused:unused@127.0.0.1:1/workforge_test_not_configured"
os.environ["SECRET_KEY"] = "test-only-signing-key-never-use-in-production"
os.environ["UPLOAD_DIR"] = str(Path(__file__).parent / ".uploads")
from alembic import command
from app.database import get_db
from app.utils.migrations import alembic_config


@pytest.fixture
def db_engine(tmp_path):
    if not TEST_URL:
        pytest.skip("WORKFORGE_TEST_DATABASE_URL not configured; PostgreSQL validation is pending")
    url = make_url(TEST_URL)
    if not url.drivername.startswith("postgresql") or not (url.database or "").startswith("workforge_test") or "neon.tech" in (url.host or ""):
        pytest.fail("Refusing non-disposable database. Use PostgreSQL database name workforge_test*; never Neon.")
    schema = "wf_test_" + uuid.uuid4().hex
    admin_engine = create_engine(TEST_URL)
    with admin_engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(TEST_URL, connect_args={"options": f"-csearch_path={schema}"})
    try:
        yield engine
    finally:
        engine.dispose()
        with admin_engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin_engine.dispose()


@pytest.fixture
def migrated_engine(db_engine):
    with db_engine.begin() as connection:
        config = alembic_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    return db_engine


@pytest.fixture
def db(migrated_engine):
    with sessionmaker(bind=migrated_engine)() as session:
        yield session


@pytest.fixture
def client(db, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    import app.main as main_module
    from app.routers import attachments
    monkeypatch.setattr(attachments, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(main_module, "engine", db.get_bind())
    def test_db():
        try:
            yield db
        except Exception:
            db.rollback()
            raise
    app.dependency_overrides[get_db] = test_db
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def users(db):
    from app.auth.security import hash_password
    from app.models.user import User, UserRole
    result = {}
    for role in UserRole:
        user = User(name=role.value, username=role.value, email=f"{role.value}@example.com", role=role,
                    hashed_password=hash_password("test-password-123"))
        db.add(user)
        result[role.value] = user
    db.commit()
    return result


@pytest.fixture
def headers(users):
    from app.auth.security import create_access_token
    return {role: {"Authorization": "Bearer " + create_access_token({"sub": str(user.id)})} for role, user in users.items()}


@pytest.fixture
def project(db, users):
    from app.models.project import Project
    row = Project(name="V2 test project", created_by=users["admin"].id)
    db.add(row)
    db.commit()
    return row
