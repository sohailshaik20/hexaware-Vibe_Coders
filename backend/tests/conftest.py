"""Test configuration.

Tests use a throw-away SQLite database and the MOCK AI, so they run anywhere
(no PostgreSQL, Azure or Docker required). Code-execution API tests use
EXECUTION_MODE=local (sub-process). Tests marked `docker` exercise the real
Docker sandbox and are skipped automatically if Docker is not available.
"""
import os
import shutil
import subprocess
import tempfile

_tmp = tempfile.mkdtemp(prefix="assess_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_tmp, 'test.db')}"
os.environ["AI_MODE"] = "mock"
os.environ["EXECUTION_MODE"] = "local"
os.environ["JWT_SECRET_KEY"] = "test-secret"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed.seed import seed  # noqa: E402


def docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=15).returncode == 0
    except Exception:
        return False


def pytest_configure(config):
    config.addinivalue_line("markers", "docker: requires a running Docker daemon")


def pytest_collection_modifyitems(config, items):
    if docker_available():
        return
    skip = pytest.mark.skip(reason="Docker daemon not available")
    for item in items:
        if "docker" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session", autouse=True)
def database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    seed(db)
    db.close()
    yield


@pytest.fixture()
def db():
    s = SessionLocal()
    yield s
    s.close()


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


def login(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin_headers(client):
    return login(client, "admin@promptforge.dev", "Forge@Admin1")


@pytest.fixture(scope="session")
def candidate_headers(client):
    return login(client, "candidate@promptforge.dev", "Forge@2026")
