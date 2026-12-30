"""
Channels name their talkgroup by contact name, and names are cut to fit the radio.
Two talkgroups must never share one: the second would transmit on the first.
"""

import csv
import io
import sys
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codeplug.bm_talkgroups import load_catalog, load_tg_names
from codeplug.builder import MAX_NAME_LEN, CodeplugBuilder, unique_contact_name
from codeplug.models import CodeplugRequest, Repeater, Talkgroup
from web.app import app

NAMES = load_tg_names()


def build(tg_ids, *, hotspot=False, names=NAMES, network="BrandMeister"):
    request = CodeplugRequest(
        dmr_id=3179879, callsign="KQ9I", city="", state="",
        include_hotspot=hotspot, hotspot_talkgroup_ids=tg_ids)
    repeaters = [] if hotspot else [Repeater(
        callsign="W9XYZ", city="Mobile", state="Alabama", country="United States",
        rx_freq=442.0, offset=5.0, color_code=1, network=network,
        status="on-air", talkgroups=[Talkgroup(i, 1) for i in tg_ids])]
    return CodeplugBuilder(request, bm_talkgroups=names).build(repeaters)


def transmits_on(codeplug):
    """The talkgroup ID each channel really keys up, in channel order."""
    ids = {c.name: c.dmr_id for c in codeplug.contacts}
    assert len(ids) == len(codeplug.contacts), "contact names must be unique"
    return [ids[ch.tx_contact] for ch in codeplug.channels]


@pytest.mark.parametrize("hotspot,network", [
    (False, "BrandMeister"), (False, "DMR-MARC"), (True, "BrandMeister")])
def test_every_catalog_talkgroup_gets_a_channel_that_transmits_on_it(hotspot, network):
    wanted = [i for i in NAMES if i != 4000]
    codeplug = build(wanted, hotspot=hotspot, network=network)
    assert transmits_on(codeplug) == wanted + [4000]
    assert max(len(c.name) for c in codeplug.contacts) <= MAX_NAME_LEN


def test_first_talkgroup_keeps_the_short_name_and_the_next_gets_its_id():
    codeplug = build([3101, 31017, 31019])
    assert [(c.name, c.dmr_id) for c in codeplug.contacts] == [
        ("BM Alabam", 3101), ("BM 31017", 31017), ("BM 31019", 31019), ("BM Disc", 4000)]


@pytest.mark.parametrize("network", ["BrandMeister", "DMR-MARC"])
@pytest.mark.parametrize("tg_id", [31017, 2049882, 16_777_215])
def test_fallback_names_stay_unique_and_within_the_limit(network, tg_id):
    """TGs 7 and 8 hold the ID-based names that `tg_id` would fall back to."""
    names = {7: f"{tg_id} Net", 8: f"{tg_id} Net", 3101: "Alabama", tg_id: "Alabama East"}
    codeplug = build([7, 8, 3101, tg_id], names=names, network=network)
    assert transmits_on(codeplug) == [7, 8, 3101, tg_id, 4000]
    assert max(len(c.name) for c in codeplug.contacts) <= MAX_NAME_LEN


def test_repeated_clashes_never_outgrow_the_limit():
    used = set()
    for _ in range(12):
        used.add(unique_contact_name("MARC Club", "MARC", 2049882, used.__contains__))
    assert len(used) == 12
    assert max(map(len, used)) <= MAX_NAME_LEN


# ---------------------------------------------------------------------------
# Talkgroups typed in by hand on the web page
# ---------------------------------------------------------------------------

def generate(manual, **overrides):
    return TestClient(app).post("/api/generate", json={
        "dmr_id": 3179879, "callsign": "KQ9I", "city": "", "state": "", "initials": "JD",
        "locations": [], "networks": [], "selected_repeaters": [], "hotspot_tg_ids": [],
        "manual_hotspot_tgs": [{"tg_id": i, "name": n} for i, n in manual], **overrides})


def generated(manual, **overrides):
    """[(frequency, talkgroup ID, call type)] per channel, and the zones."""
    response = generate(manual, **overrides)
    assert response.status_code == 200, response.text
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    rows = lambda name: list(csv.DictReader(io.StringIO(archive.read(name).decode())))
    contacts = {t["Name"]: t for t in rows("talk_groups.csv")}
    assert max(map(len, contacts)) <= MAX_NAME_LEN
    channels = [(float(c["RX Frequency[MHz]"]), int(contacts[c["TX Contact"]]["ID"]),
                 contacts[c["TX Contact"]]["Type"]) for c in rows("channels.csv")]
    return channels, rows("zones.csv")


@pytest.mark.parametrize("manual,expected", [
    ([(12345, "Club"), (67890, "Club"), (12345, "Club")], [12345, 67890, 4000]),
    # The ID-based fallback name is itself already taken.
    ([(11111, "Club"), (22222, "HS 67890"), (67890, "Club")], [11111, 22222, 67890, 4000]),
    # The user's own talkgroup holds the disconnect channel's usual name.
    ([(12345, "HS Disc")], [12345, 4000]),
])
def test_manual_talkgroups_each_get_their_own_channel(manual, expected):
    channels, [zone] = generated(manual)
    assert [tg for _, tg, _ in channels] == expected
    members = zone["Channel Members"].split("|")
    assert len(set(members)) == len(members) == len(expected)


def test_manual_talkgroup_named_like_a_repeater_channel_is_kept():
    repeater = Repeater(
        callsign="W9XYZ", city="Mobile", state="Alabama", country="United States",
        rx_freq=442.0, offset=5.0, color_code=1, network="BrandMeister",
        status="on-air", talkgroups=[Talkgroup(91, 1)])
    with patch("codeplug.radioid.search_repeaters", return_value=[repeater]):
        channels, _ = generated(
            [(91, "Mobile WW")], locations=[{"city": "", "state": "Alabama"}],
            selected_repeaters=["W9XYZ:442.00000"])
    assert [(f, tg) for f, tg, _ in channels] == [
        (442.0, 91), (442.0, 4000), (433.55, 91), (433.55, 4000)]


def test_manual_parrot_is_a_private_call():
    channels, _ = generated([(9990, "Echo")])
    assert channels[0][1:] == (9990, "Private Call")


def test_manual_id_beyond_the_dmr_range_is_refused_by_name():
    response = generate([(12345678901234, "Typo")])
    assert response.status_code == 400
    assert "12345678901234" in response.json()["detail"]


# ---------------------------------------------------------------------------
# Zones: a channel in no zone cannot be selected on the radio
# ---------------------------------------------------------------------------

def check_zones(channels, zones, wanted):
    """Every wanted talkgroup is in a zone; every zone fits and ends in Disconnect."""
    reached = set()
    for members in zones:
        assert len(members) <= 64
        assert channels[members[-1]] == 4000
        reached.update(channels[m] for m in members)
    assert reached == set(wanted) | {4000}


@pytest.mark.parametrize("count", [62, 63, 64, 65, 200])
@pytest.mark.parametrize("hotspot", [False, True])
def test_builder_zones_hold_every_channel(count, hotspot):
    wanted = [i for i in NAMES if i != 4000][:count]
    codeplug = build(wanted, hotspot=hotspot)
    channels = dict(zip([c.name for c in codeplug.channels], transmits_on(codeplug)))
    check_zones(channels, [z.channels for z in codeplug.zones], wanted)
    assert len({z.name for z in codeplug.zones}) == len(codeplug.zones)


@pytest.mark.parametrize("wanted", [
    *[[t["id"] for t in load_catalog()["US Regional"]][:n] for n in (63, 64, 65, 322)],
    [t["id"] for t in load_catalog()["US Regional"]][:62] + [26233, 262339],
])
def test_exported_hotspot_zones_hold_every_channel(wanted):
    response = generate([], hotspot_tg_ids=wanted)
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    rows = lambda name: list(csv.DictReader(io.StringIO(archive.read(name).decode())))
    ids = {t["Name"]: int(t["ID"]) for t in rows("talk_groups.csv")}
    channels = {c["Channel Name"]: ids[c["TX Contact"]] for c in rows("channels.csv")}
    check_zones(channels, [z["Channel Members"].split("|") for z in rows("zones.csv")], wanted)
