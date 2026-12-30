"""Edge cases of CodeplugBuilder and its name helpers."""

import csv
import io

import pytest

from codeplug import csv_export
from codeplug.builder import (
    MAX_NAME_LEN,
    CodeplugBuilder,
    make_channel_name,
    make_rx_group_name,
    make_zone_name,
)
from codeplug.defaults import defaults_for_network
from codeplug.models import CodeplugRequest, Repeater, Talkgroup

LONG_CITY = "Rancho Santa Margarita"


def request(**overrides):
    fields = dict(dmr_id=3179879, callsign="KQ9I", city="Chicago",
                  state="Illinois", include_hotspot=False)
    return CodeplugRequest(**{**fields, **overrides})


def repeater(city="Chicago", rx_freq=442.0625, talkgroups=None, network="BrandMeister"):
    if talkgroups is None:
        talkgroups = [Talkgroup(91, 1, "Worldwide"), Talkgroup(3117, 1, "Illinois")]
    return Repeater(
        callsign="W9XYZ", city=city, state="Illinois", country="United States",
        rx_freq=rx_freq, offset=5.0, color_code=7, network=network,
        status="on-air", talkgroups=talkgroups,
    )


def rows(text):
    return list(csv.DictReader(io.StringIO(text)))


# ---------------------------------------------------------------------------
# Empty results
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("overrides", [
    {},
    {"include_hotspot": True, "hotspot_talkgroup_ids": []},
    {"include_hotspot": False, "hotspot_talkgroup_ids": [91]},
])
def test_no_repeaters_and_no_hotspot_builds_an_empty_codeplug(overrides):
    codeplug = CodeplugBuilder(request(**overrides)).build([])
    assert (codeplug.contacts, codeplug.channels, codeplug.zones) == ([], [], [])
    # The radio's own ID must survive: dmr_id.csv is written from it.
    assert [(r["Radio ID"], r["Radio Name"])
            for r in rows(csv_export.write_dmr_id_csv(codeplug))] == [("3179879", "KQ9I")]


def test_repeater_without_talkgroups_gets_its_network_defaults():
    codeplug = CodeplugBuilder(request()).build([repeater(talkgroups=[], network="DMR-MARC")])
    programmed = {c.dmr_id for c in codeplug.contacts}
    assert programmed == {tg.id for tg in defaults_for_network("DMR-MARC")}


# ---------------------------------------------------------------------------
# Duplicate frequencies
# ---------------------------------------------------------------------------

def test_repeaters_sharing_city_and_frequency_stay_distinct():
    """Twelve identical repeaters also cover the two-digit '10', '11', '12' suffixes."""
    codeplug = CodeplugBuilder(request()).build([repeater() for _ in range(12)])

    channel_names = [c.name for c in codeplug.channels]
    zone_names = [z.name for z in codeplug.zones]
    assert len(channel_names) == len(set(channel_names)) == 12 * 3  # 2 TGs + disconnect
    assert len(zone_names) == len(set(zone_names)) == 12
    assert max(map(len, channel_names + zone_names)) <= MAX_NAME_LEN

    # Each zone lists its own repeater's channels, not another's.
    members = [m for z in codeplug.zones for m in z.channels]
    assert sorted(members) == sorted(channel_names)


def test_frequency_suffix_appears_only_when_a_city_has_several_repeaters():
    codeplug = CodeplugBuilder(request()).build([
        repeater(city="Skokie", rx_freq=443.100),
        repeater(city="Chicago", rx_freq=442.0625),
        repeater(city="Chicago", rx_freq=443.975),
    ])
    assert [z.name for z in codeplug.zones] == ["Chicag062 BM", "Chicag975 BM", "Skokie BM"]


# ---------------------------------------------------------------------------
# Name truncation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("use_freq", [True, False])
@pytest.mark.parametrize("network", ["BrandMeister", "DMR-MARC"])
@pytest.mark.parametrize("city", ["Ely", LONG_CITY, "St. Mary's-by-the-Sea"])
def test_rx_group_name_never_exceeds_the_cps_limit_of_11(city, network, use_freq):
    """The CPS silently writes None for a reference longer than 11 characters."""
    name = make_rx_group_name(city, 442.0625, network, use_freq)
    assert 0 < len(name) <= 11
    assert name.endswith("MARC" if network == "DMR-MARC" else "BM")
    assert ("062" in name) is use_freq


@pytest.mark.parametrize("use_freq", [True, False])
@pytest.mark.parametrize("tg_id,desc,suffix", [
    (91, "", " WW"),
    (310, "", " TAC310"),
    (3170603, "Statewide-Emergency Net", " Statew"),
    (3170603, "", " T31706"),
])
def test_channel_name_shortens_the_city_and_keeps_the_talkgroup(tg_id, desc, suffix, use_freq):
    name = make_channel_name(LONG_CITY, 442.0625, tg_id, 1, use_freq, desc)
    assert len(name) == MAX_NAME_LEN
    assert name.endswith(suffix)
    assert name.startswith("Ra")
    assert ("062" in name) is use_freq


def test_zone_name_shortens_the_city_and_keeps_the_network():
    assert make_zone_name(LONG_CITY, 442.0625, "DMR-MARC") == "Ranc062 MARC"


# ---------------------------------------------------------------------------
# Hotspot-only
# ---------------------------------------------------------------------------

def test_hotspot_only_codeplug():
    codeplug = CodeplugBuilder(request(
        include_hotspot=True, hotspot_freq=433.550, hotspot_talkgroup_ids=[91, 9990],
    )).build([])

    assert [z.name for z in codeplug.zones] == ["Hotspot"]
    assert codeplug.zones[0].channels == [c.name for c in codeplug.channels]

    call_types = {c.dmr_id: c.call_type for c in codeplug.contacts}
    # Parrot only answers a private call; disconnect is always appended.
    assert call_types == {91: "Group Call", 9990: "Private Call", 4000: "Group Call"}

    for ch in codeplug.channels:
        assert (ch.rx_freq, ch.tx_freq) == (433.550, 433.550)
        assert (ch.color_code, ch.timeslot) == (1, 2)
        assert (ch.power, ch.tx_admit) == ("Low", "Allow TX")


def test_hotspot_disconnect_is_not_duplicated_when_selected():
    codeplug = CodeplugBuilder(request(
        include_hotspot=True, hotspot_talkgroup_ids=[91, 4000],
    )).build([])
    assert [c.dmr_id for c in codeplug.contacts].count(4000) == 1
    assert len(codeplug.channels) == 2


# ---------------------------------------------------------------------------
# DMR ID binding
# ---------------------------------------------------------------------------

def test_every_channel_binds_to_the_radio_id_table():
    """A channel whose DMR ID name is missing from dmr_id.csv shows as 'Null Ch.'."""
    codeplug = CodeplugBuilder(request(
        include_hotspot=True, hotspot_talkgroup_ids=[91],
    )).build([repeater(), repeater(city="Skokie", network="DMR-MARC", talkgroups=[])])

    [radio] = rows(csv_export.write_dmr_id_csv(codeplug))
    channels = rows(csv_export.write_channels_csv(codeplug))
    assert (radio["Radio ID"], radio["Radio Name"]) == ("3179879", "KQ9I")
    assert {c["DMR ID"] for c in channels} == {radio["Radio Name"]}
    assert codeplug.validate() == []


def test_missing_callsign_is_reported():
    codeplug = CodeplugBuilder(request(callsign="")).build([repeater()])
    assert any("no radio_name" in w for w in codeplug.validate())
