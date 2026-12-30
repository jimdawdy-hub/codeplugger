"""RadioID client: paging, filtering and record parsing, against canned responses."""

import httpx
import pytest

from codeplug import radioid

RECORD = {
    "locator": 311701, "callsign": "W9XYZ", "city": "Chicago", "state": "Illinois",
    "country": "United States", "frequency": "442.06250", "offset": "+5.000",
    "color_code": 3, "ipsc_network": "BrandMeister", "status": "On-Air",
    "talkgroups": [
        {"talkgroup": "91", "timeslot": "1", "description": "Worldwide"},
        {"talkgroup": None, "timeslot": 2},
        {"talkgroup": 9},
    ],
}


def respond(*records):
    return lambda request: httpx.Response(200, json={"results": list(records)})


def test_repeater_record_is_parsed_into_typed_fields(mock_http):
    mock_http(radioid, respond(RECORD))
    [rep] = radioid.search_repeaters(state="Illinois")

    assert (rep.callsign, rep.city, rep.state, rep.locator) == (
        "W9XYZ", "Chicago", "Illinois", 311701)
    assert (rep.rx_freq, rep.tx_freq, rep.color_code) == (442.0625, 447.0625, 3)
    # The entry with no talkgroup number is dropped; a missing slot means 1.
    assert [(tg.id, tg.timeslot, tg.description) for tg in rep.talkgroups] == [
        (91, 1, "Worldwide"), (9, 1, "")]


@pytest.mark.parametrize("offset,tx_freq", [
    ("+5.000", 447.0), ("-5.000", 437.0), (" -0.600 ", 441.4), (5, 447.0), ("0", 442.0),
    ("+5 MHZ", 447.0), ("+5 mzh", 447.0), ("+ 5.000", 447.0),  # as found on RadioID
])
def test_offset_formats(mock_http, offset, tx_freq):
    mock_http(radioid, respond({**RECORD, "frequency": "442.0", "offset": offset}))
    assert radioid.search_repeaters()[0].tx_freq == tx_freq


@pytest.mark.parametrize("offset", ["n/a", "", "-", None, "nan", "5-6"])
def test_repeater_with_unknown_offset_is_skipped_not_guessed(mock_http, offset):
    mock_http(radioid, respond({**RECORD, "offset": offset}, {**RECORD, "callsign": "GOOD"}))
    skipped = []
    assert [r.callsign for r in radioid.search_repeaters(skipped=skipped)] == ["GOOD"]
    assert skipped == ["W9XYZ 442.0625: transmit offset not listed"]


@pytest.mark.parametrize("frequency,offset", [
    ("145.37", "-6.000"),     # transmits on 139.37
    ("446.0", "+5.000"),      # transmits on 451
    ("442.0", "+600 kHz"),    # the unit is not converted, so this is no 0.6
    ("142.825", "+5.000"),    # transmits in band, but receives outside it
    ("927.0125", "-25.000"),  # a band the radio does not have
    ("0", "+5.000"),
])
def test_repeater_outside_the_radios_ham_bands_is_skipped(mock_http, frequency, offset):
    mock_http(radioid, respond({**RECORD, "frequency": frequency, "offset": offset}))
    skipped = []
    assert radioid.search_repeaters(skipped=skipped) == []
    assert len(skipped) == 1 and "outside the 2 m and 70 cm ham bands" in skipped[0]


def test_cross_band_repeater_is_kept(mock_http):
    mock_http(radioid, respond({**RECORD, "frequency": "443.5", "offset": "-297.4"}))
    assert radioid.search_repeaters()[0].tx_freq == 146.1


def test_search_keeps_on_air_repeaters_of_the_requested_networks(mock_http):
    mock_http(radioid, respond(
        {**RECORD, "callsign": "KEEP1"},
        {**RECORD, "callsign": "KEEP2", "ipsc_network": "BRANDMEISTER"},
        {**RECORD, "callsign": "OFFAIR", "status": "off-air"},
        {**RECORD, "callsign": "NOSTATUS", "status": ""},
        {**RECORD, "callsign": "OTHERNET", "ipsc_network": "DMR-MARC"},
    ))
    found = radioid.search_repeaters(networks=["BrandMeister"])
    assert [r.callsign for r in found] == ["KEEP1", "KEEP2"]


def test_search_reads_every_page(mock_http):
    def handler(request):
        page = int(request.url.params["page"])
        return httpx.Response(200, json={
            "page": page, "pages": 3, "results": [{**RECORD, "callsign": f"P{page}"}]})

    sent = mock_http(radioid, handler)
    found = radioid.search_repeaters(state="Illinois", city="Chicago")

    assert [r.callsign for r in found] == ["P1", "P2", "P3"]
    assert len(sent) == 3
    assert dict(sent[0].url.params) == {
        "country": "United States", "state": "Illinois", "city": "Chicago",
        "per_page": "200", "page": "1"}


def test_search_with_no_results(mock_http):
    mock_http(radioid, respond())
    assert radioid.search_repeaters(state="Guam") == []


def test_lookup_user(mock_http):
    sent = mock_http(radioid, respond({"id": 3179879, "callsign": "KQ9I"}))
    assert radioid.lookup_user(3179879)["callsign"] == "KQ9I"
    assert sent[0].url.params["id"] == "3179879"


def test_lookup_user_not_found(mock_http):
    mock_http(radioid, respond())
    assert radioid.lookup_user(1) is None


def test_server_error_is_raised_not_read_as_no_results(mock_http):
    mock_http(radioid, lambda request: httpx.Response(503))
    with pytest.raises(httpx.HTTPStatusError):
        radioid.search_repeaters(state="Illinois")
