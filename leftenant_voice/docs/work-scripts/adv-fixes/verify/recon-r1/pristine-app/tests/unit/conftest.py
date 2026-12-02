"""The engine registry every unit test uses: two stubs, no model and no GPU."""
import time

import pytest

import app
from stubs import StubEngine, fake_render


@pytest.fixture
def engines(monkeypatch):
    """Two stub engines as the registry, `alpha` as the ENGINE default, and no model or GPU."""
    stubs = {"alpha": StubEngine("alpha"), "beta": StubEngine("beta")}
    monkeypatch.setattr(app, "ENGINES", stubs)
    monkeypatch.setattr(app, "DEFAULT_ENGINE", "alpha")
    monkeypatch.setattr(app, "write_render", fake_render)
    monkeypatch.setattr(app, "loaded_engine", None)
    monkeypatch.setattr(app, "state", "loading")
    monkeypatch.setattr(app, "load_error", None)
    monkeypatch.setattr(app, "last_request", time.monotonic())
    return stubs
