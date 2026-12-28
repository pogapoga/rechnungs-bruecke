import pytest

from app.main import app


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIDGE_DB", str(tmp_path / "test.db"))
    yield
    app.dependency_overrides.clear()
