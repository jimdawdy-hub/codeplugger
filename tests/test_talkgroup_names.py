"""
Channels name their talkgroup by contact name, and names are cut to fit the radio.
Two talkgroups must never share one: the second would transmit on the first.
"""

import csv
import io
import sys
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codeplug.bm_talkgroups import load_tg_names
from codeplug.builder import MAX_NAME_LEN, CodeplugBuilder
from codeplug.models import CodeplugRequest, Repeater, Talkgroup
from web.app import app

NAMES = load_tg_names()


def build(tg_ids, *, hotspot=False, names=NAMES):
    request = CodeplugRequest(
        dmr_id=3179879, callsign="KQ9I", city="", state="",
        include_hotspot=hotspot, hotspot_talkgroup_ids=tg_ids)
    repeaters = [] if hotspot else [Repeater(
        callsign="W9XYZ", city="Mobile", state="Alabama", country="United States",
        rx_freq=442.0, offset=5.0, color_code=1, network="BrandMeister",
        status="on-air", talkgroups=[Talkgroup(i, 1) for i in tg_ids])]
    return CodeplugBuilder(request, bm_talkgroups=names).build(repeaters)


def transmits_on(codeplug):
    """The talkgroup ID each channel really keys up, in channel order."""
    ids = {c.name: c.dmr_id for c in codeplug.contacts}
    assert len(ids) == len(codeplug.contacts), "contact names must be unique"
    return [ids[ch.tx_contact] for ch in codeplug.channels]


@pytest.mark.parametrize("hotspot", [False, True])
def test_every_catalog_talkgroup_gets_a_channel_that_transmits_on_it(hotspot):
    wanted = [i for i in NAMES if i != 4000]
    codeplug = build(wanted, hotspot=hotspot)
    assert transmits_on(codeplug) == wanted + [4000]
    assert max(len(c.name) for c in codeplug.contacts) <= MAX_NAME_LEN


def test_first_talkgroup_keeps_the_short_name_and_the_next_gets_its_id():
    codeplug = build([3101, 31017, 31019])
    assert [(c.name, c.dmr_id) for c in codeplug.contacts] == [
        ("BM Alabam", 3101), ("BM 31017", 31017), ("BM 31019", 31019), ("BM Disc", 4000)]


def test_an_id_like_name_taken_by_another_talkgroup_is_not_reused():
    names = {7: "31017 Net", 3101: "Alabama", 31017: "Alabama East"}
    assert transmits_on(build([7, 3101, 31017], names=names)) == [7, 3101, 31017, 4000]


def test_manual_hotspot_talkgroups_with_the_same_name_both_survive():
    response = TestClient(app).post("/api/generate", json={
        "dmr_id": 3179879, "callsign": "KQ9I", "city": "", "state": "", "initials": "JD",
        "locations": [], "networks": [], "selected_repeaters": [], "hotspot_tg_ids": [],
        "manual_hotspot_tgs": [{"tg_id": 12345, "name": "Club"}, {"tg_id": 67890, "name": "Club"},
                               {"tg_id": 12345, "name": "Club"}]})
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    rows = lambda name: list(csv.DictReader(io.StringIO(archive.read(name).decode())))
    ids = {t["Name"]: t["ID"] for t in rows("talk_groups.csv")}
    assert [ids[c["TX Contact"]] for c in rows("channels.csv")] == ["12345", "67890", "4000"]
