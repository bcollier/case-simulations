"""Shared fixtures. Every test runs offline: no API keys, no Supabase, and a fresh
SQLite file per test, so nothing ever reaches the network or a real database."""
import os

os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["ELEVENLABS_API_KEY"] = ""
os.environ["SUPABASE_URL"] = ""
os.environ["FOG_ADMIN_KEY"] = "test-admin-key"

import pytest  # noqa: E402

from fogline import config, settings  # noqa: E402
from helpers import ADMIN_KEY  # noqa: E402


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    """Isolate each test: empty keys, local SQLite in a temp folder, known admin key."""
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "")
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "")
    monkeypatch.setattr(config, "SUPABASE_URL", "")
    monkeypatch.setattr(config, "SUPABASE_KEY", "")
    monkeypatch.setattr(config, "ADMIN_KEY", ADMIN_KEY)
    monkeypatch.setattr(config, "SQLITE_PATH", str(tmp_path / "runs.db"))
    settings.clear_cache()   # model choices are cached between calls; start every test from the defaults


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from fogline.app import app
    return TestClient(app)
