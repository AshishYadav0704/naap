import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture()
def client(monkeypatch):
    """A fresh app + database for each test, with no API keys set."""
    tmp = tempfile.mkdtemp(prefix="naap-test-")
    monkeypatch.setenv("DATA_DIR", tmp)
    for key in ("SARVAM_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    from app import config
    from app.providers import registry

    config.get_settings.cache_clear()
    registry.reset_providers()
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c
    config.get_settings.cache_clear()
    registry.reset_providers()
    os.environ.pop("DATA_DIR", None)
