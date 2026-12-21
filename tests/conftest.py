"""Shared pytest fixtures for the test suite.

A fixture is just a function pytest runs before a test that needs it (declared
by naming it as a test's argument). Here `temp_db` points the app at a fresh,
throwaway SQLite file for every test, so tests never touch backend/data/aluminium_DB.db
and never affect each other.
"""
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db.database import init_db
from app.main import app


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point settings.DB_FILE at a per-test SQLite file and seed it."""
    monkeypatch.setattr(settings, "DB_FILE", str(tmp_path / "test.db"))
    init_db(reset=True)


@pytest.fixture
def client(temp_db):
    """A FastAPI TestClient wired to the temp_db fixture above."""
    with TestClient(app) as test_client:
        yield test_client
