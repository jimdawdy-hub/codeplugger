"""
Shared fixtures.

No test may reach the network, or read the developer's own BrandMeister key and
cache from ~/.config. Both are enforced here for every test.
"""

import functools
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codeplug import brandmeister


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    def refuse(self, request):
        # pytest.fail raises a BaseException, so the client code's broad
        # `except Exception` handlers cannot swallow it.
        pytest.fail(f"live network call: {request.method} {request.url}")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", refuse)
    monkeypatch.delenv("BM_API_KEY", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(brandmeister, "_DEVICES_CACHE", tmp_path / "devices.json")
    monkeypatch.setattr(brandmeister, "_TALKGROUPS_CACHE", tmp_path / "talkgroups.json")


@pytest.fixture
def mock_http(monkeypatch):
    """
    mock_http(module, handler) answers every HTTP request `module` makes with
    handler(request), and returns the list those requests are recorded in.
    """
    def install(module, handler):
        sent = []

        def record(request):
            sent.append(request)
            return handler(request)

        client = functools.partial(httpx.Client, transport=httpx.MockTransport(record))
        monkeypatch.setattr(module, "httpx", SimpleNamespace(Client=client))
        return sent

    return install
