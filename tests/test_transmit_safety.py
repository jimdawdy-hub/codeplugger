"""Nothing the app offers or exports may transmit outside the 2 m and 70 cm ham bands."""

import httpx
import pytest
from fastapi.testclient import TestClient

from codeplug import radioid, repeater_db
from web.app import app

client = TestClient(app)


def analog_results(state):
    response = client.post("/api/search-analog", json={"locations": [{"city": "", "state": state}]})
    return response.json()["repeaters"]


def generate(analog):
    return client.post("/api/generate", json={
        "dmr_id": 3179879, "callsign": "KQ9I", "city": "", "state": "", "initials": "JD",
        "locations": [], "networks": [], "selected_repeaters": [], "hotspot_tg_ids": [],
        "selected_analog": analog})


def test_every_bundled_analog_repeater_transmits_in_band():
    conn = repeater_db.get_connection()
    found = repeater_db.search_analog(conn)
    conn.close()
    assert len(found) > 16_000
    assert [r for r in found if not (144 <= r.tx_freq <= 148 or 420 <= r.tx_freq <= 450)] == []


def test_a_bad_record_does_not_hide_the_good_one():
    """N1RS on 442.8 is listed twice, first with a 10 m input."""
    [n1rs] = [r for r in analog_results("Pennsylvania")
              if (r["callsign"], r["rx_freq"]) == ("N1RS", 442.8)]
    assert (n1rs["tx_freq"], n1rs["ctcss_encode"]) == (447.8, "131.8")


@pytest.mark.parametrize("rx,tx", [(442.8, 29.58), (147.52, 148.12), (29.58, 442.8)])
def test_generate_refuses_an_out_of_band_analog_channel(rx, tx):
    response = generate([{"name": "Leechburg", "callsign": "N1RS", "rx_freq": rx,
                          "tx_freq": tx, "ctcss_encode": "None", "state": "Pennsylvania"}])
    assert response.status_code == 400
    assert "Leechburg" in response.json()["detail"]


def test_search_reports_the_repeaters_it_left_out(mock_http):
    record = {"city": "Mobile", "state": "Alabama", "country": "United States",
              "color_code": 1, "ipsc_network": "BrandMeister", "status": "on-air",
              "frequency": "442.0", "talkgroups": []}
    mock_http(radioid, lambda request: httpx.Response(200, json={"results": [
        {**record, "callsign": "BAD", "offset": ""},
        {**record, "callsign": "GOOD", "offset": "+5.000"}]}))
    data = client.post("/api/search-repeaters", json={
        "locations": [{"city": "", "state": "Alabama"}], "networks": ["BrandMeister"]}).json()
    assert [r["callsign"] for r in data["repeaters"]] == ["GOOD"]
    assert data["skipped"] == ["BAD 442.0: transmit offset not listed"]
