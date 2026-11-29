"""RESEARCH_API_ENABLED keeps /eval and /knowledge-graph out of the production API."""
import importlib

import pytest

import app.config
import app.main


@pytest.fixture(autouse=True)
def _restore_app():
    yield
    importlib.reload(app.main)  # monkeypatch has restored the setting by now


def _paths(enabled: bool, monkeypatch) -> set[str]:
    monkeypatch.setattr(app.config.settings, "RESEARCH_API_ENABLED", enabled)
    module = importlib.reload(app.main)
    return set(module.app.openapi()["paths"])


def test_research_endpoints_are_off_when_the_flag_is_off(monkeypatch):
    paths = _paths(False, monkeypatch)
    assert "/api/v1/chat/ask" in paths
    assert not any(path.startswith(("/api/v1/eval", "/api/v1/knowledge-graph")) for path in paths)


def test_research_endpoints_are_on_by_default(monkeypatch):
    paths = _paths(True, monkeypatch)
    assert "/api/v1/eval/run" in paths
    assert "/api/v1/knowledge-graph/stats" in paths
