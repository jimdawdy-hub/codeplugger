"""BrandMeister client: key lookup, caching and device parsing. conftest isolates ~/.config."""

import json
from pathlib import Path

import httpx
import pytest

from codeplug import brandmeister as bm


def fail_if_called(request):
    pytest.fail(f"unexpected request: {request.url}")


# ---------------------------------------------------------------------------
# API key
# ---------------------------------------------------------------------------

def test_without_a_key_nothing_is_requested(mock_http):
    mock_http(bm, fail_if_called)
    assert bm.get_all_devices() == []
    assert bm.get_all_talkgroups() == {}
    assert bm.get_device_talkgroups(311701) == []


def test_environment_key_wins_over_the_config_file(monkeypatch):
    config = Path.home() / ".config" / "dmr-codeplug.json"
    config.parent.mkdir()
    config.write_text(json.dumps({"brandmeister_api_key": "from-file"}))
    assert bm._load_api_key() == "from-file"

    monkeypatch.setenv("BM_API_KEY", "from-env")
    assert bm._load_api_key() == "from-env"


# ---------------------------------------------------------------------------
# Device index
# ---------------------------------------------------------------------------

def test_index_holds_repeaters_but_not_simplex_hotspots():
    repeater = {"id": 1, "callsign": " w9xyz ", "tx": "442.0625", "rx": "447.0625"}
    second = {"id": 2, "callsign": "W9XYZ", "tx": "443.0", "rx": "448.0"}
    index = bm.build_repeater_index([
        repeater, second,
        {"id": 3, "callsign": "KQ9I", "tx": "433.55", "rx": "433.55"},
        {"id": 4, "callsign": None, "tx": "1", "rx": "2"},
    ])
    assert index == {"W9XYZ": [repeater, second]}
    assert bm.is_on_brandmeister("w9xyz", index)
    assert not bm.is_on_brandmeister("KQ9I", index)
    assert bm.get_repeater_records("nobody", index) == []


# ---------------------------------------------------------------------------
# Caching
# ---------------------------------------------------------------------------

def test_devices_are_fetched_once_then_cached(mock_http):
    sent = mock_http(bm, lambda request: httpx.Response(200, json=[{"id": len(sent)}]))

    assert bm.get_all_devices("key") == [{"id": 1}]
    assert bm.get_all_devices("key") == [{"id": 1}]
    assert len(sent) == 1
    assert sent[0].headers["Authorization"] == "Bearer key"

    assert bm.get_all_devices("key", force_refresh=True) == [{"id": 2}]


def test_talkgroup_ids_are_integers_fresh_and_cached(mock_http):
    sent = mock_http(bm, lambda request: httpx.Response(200, json={"91": "World-wide"}))
    assert bm.get_all_talkgroups("key") == {91: "World-wide"}
    assert bm.get_all_talkgroups("key") == {91: "World-wide"}
    assert len(sent) == 1


def test_corrupt_cache_is_replaced(mock_http):
    bm._DEVICES_CACHE.write_text("{truncated")
    mock_http(bm, lambda request: httpx.Response(200, json=[{"id": 7}]))
    assert bm.get_all_devices("key") == [{"id": 7}]
    assert json.loads(bm._DEVICES_CACHE.read_text()) == {"devices": [{"id": 7}]}


# ---------------------------------------------------------------------------
# Static talkgroups of one device
# ---------------------------------------------------------------------------

def test_device_talkgroups(mock_http):
    static = [{"talkgroup": "3117", "slot": "1", "repeaterid": "311701"}]
    sent = mock_http(bm, lambda request: httpx.Response(200, json=static))
    assert bm.get_device_talkgroups(311701, "key") == static
    assert sent[0].url.path == "/v2/device/311701/talkgroup/"


@pytest.mark.parametrize("response", [
    httpx.Response(404), httpx.Response(500), httpx.Response(200, text="not json"),
    httpx.Response(200, json=None),
])
def test_device_talkgroups_degrades_to_empty(mock_http, response):
    """Enrichment is optional: a BrandMeister fault must not block a codeplug."""
    mock_http(bm, lambda request: response)
    assert bm.get_device_talkgroups(311701, "key") == []
