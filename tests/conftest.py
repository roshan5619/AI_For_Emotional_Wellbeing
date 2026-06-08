import os
import sys
import tempfile

# Ensure repo root is importable and the app stays fully offline during tests.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ["AURA_DISABLE_TRANSFORMER"] = "1"  # fast, offline lexicon path for tests

import pytest  # noqa: E402

from aura.wellbeing import store  # noqa: E402


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Give every test a fresh SQLite file so they don't interfere."""
    db = tmp_path / "test.db"
    store.init_db(f"sqlite:///{db}")
    store.reset()
    yield
